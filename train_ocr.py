import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from PIL import Image
import pandas as pd
import os
import itertools
import random
import matplotlib.pyplot as plt
import jiwer 

class SimpleCRNN(nn.Module):
    def __init__(self, num_chars):
        super(SimpleCRNN, self).__init__()
        self.cnn = nn.Sequential(
            nn.Conv2d(1, 64, kernel_size=3, padding=1), nn.ReLU(), nn.MaxPool2d(kernel_size=2, stride=2),
            nn.Conv2d(64, 128, kernel_size=3, padding=1), nn.ReLU(), nn.MaxPool2d(kernel_size=2, stride=2),
            nn.Conv2d(128, 256, kernel_size=3, padding=1), nn.ReLU(),
            nn.Conv2d(256, 256, kernel_size=3, padding=1), nn.ReLU(), nn.MaxPool2d(kernel_size=(2,1), stride=(2,1)),
            nn.Conv2d(256, 512, kernel_size=3, padding=1), nn.BatchNorm2d(512), nn.ReLU(),
            nn.Conv2d(512, 512, kernel_size=3, padding=1), nn.BatchNorm2d(512), nn.ReLU(), nn.MaxPool2d(kernel_size=(2,1), stride=(2,1)),
        )
        self.rnn = nn.LSTM(1024, 256, bidirectional=True, num_layers=2, batch_first=True, dropout=0.5)
        self.fc = nn.Linear(512, num_chars) 

    def forward(self, x):
        x = self.cnn(x)
        b, c, h, w = x.size()
        x = x.permute(0, 3, 1, 2)
        x = x.reshape(b, w, c * h)
        x, _ = self.rnn(x)
        x = self.fc(x)
        return x

class HandwritingDataset(Dataset):
    def __init__(self, csv_file, img_dir, char_to_int, transform=None):
        self.labels_df = pd.read_csv(csv_file)
        self.img_dir = img_dir
        self.transform = transform
        self.char_to_int = char_to_int

    def __len__(self):
        return len(self.labels_df)

    def __getitem__(self, idx):
        img_name = os.path.join(self.img_dir, self.labels_df.iloc[idx, 0])
        image = Image.open(img_name).convert('L')
        label_text = self.labels_df.iloc[idx, 1]
        label_encoded = [self.char_to_int[char] for char in str(label_text)]
        if self.transform:
            image = self.transform(image)
        return image, torch.tensor(label_encoded, dtype=torch.long), str(label_text)

def collate_fn(batch):
    images, labels_encoded, labels_text = zip(*batch)
    images = torch.stack(images, 0)
    label_lengths = torch.IntTensor([len(label) for label in labels_encoded])
    labels_encoded = torch.cat(labels_encoded, 0)
    return images, labels_encoded, label_lengths, labels_text

def decode_output(output_tensor, int_to_char_map):
    pred_indices = torch.argmax(output_tensor, dim=2) 
    decoded_texts = []
    for indices in pred_indices:
        grouped = [key for key, _ in itertools.groupby(indices)]
        decoded = "".join([int_to_char_map[int(k)] for k in grouped if k != 0])
        decoded_texts.append(decoded)
    return decoded_texts

def train_model(data_dir, labels_csv, epochs=50):

    labels_df = pd.read_csv(labels_csv)
    all_chars = sorted(list(set(''.join(labels_df['label'].astype(str)))))
    char_list = ['[blank]'] + all_chars
    num_chars = len(char_list)
    char_to_int = {char: i for i, char in enumerate(char_list)}
    int_to_char = {i: char for i, char in enumerate(char_list)} 
    
    print(f"Custom character set size: {num_chars}")

    transform = transforms.Compose([
        transforms.Resize((32, 128)),
        transforms.ToTensor(),
        transforms.Normalize((0.5,), (0.5,))
    ])

    dataset = HandwritingDataset(csv_file=labels_csv, img_dir=data_dir, char_to_int=char_to_int, transform=transform)
    
    train_size = int(0.9 * len(dataset))
    val_size = len(dataset) - train_size
    train_dataset, val_dataset = torch.utils.data.random_split(dataset, [train_size, val_size])
    
    train_loader = DataLoader(train_dataset, batch_size=16, shuffle=True, collate_fn=collate_fn)
    val_loader = DataLoader(val_dataset, batch_size=16, shuffle=False, collate_fn=collate_fn)
    
    print(f"Training on {len(train_dataset)} samples, validating on {len(val_dataset)} samples.")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = SimpleCRNN(num_chars).to(device)
    criterion = nn.CTCLoss(blank=0, zero_infinity=True)
    optimizer = optim.Adam(model.parameters(), lr=0.001)

    history = {'loss': [], 'accuracy': [], 'cer': []}

    print(f"Using device: {device}")

    for epoch in range(epochs):
        model.train()
        epoch_loss = 0
        for images, labels, label_lengths, _ in train_loader:
            images = images.to(device)
            optimizer.zero_grad()
            
            outputs = model(images)
            log_probs = nn.functional.log_softmax(outputs, dim=2).permute(1, 0, 2)
            input_lengths = torch.full(size=(images.size(0),), fill_value=log_probs.size(0), dtype=torch.long)
            loss = criterion(log_probs, labels, input_lengths, label_lengths)
            
            if torch.isinf(loss) or torch.isnan(loss):
                continue
                
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5)
            optimizer.step()
            epoch_loss += loss.item()
        
        avg_epoch_loss = epoch_loss / len(train_loader)
        
        model.eval()
        all_decoded = []
        all_labels = []
        with torch.no_grad():
            for images, _, _, labels_text in val_loader:
                images = images.to(device)
                outputs = model(images)
                decoded = decode_output(outputs, int_to_char)
                all_decoded.extend(decoded)
                all_labels.extend(labels_text)
        
        cer = jiwer.cer(all_labels, all_decoded)
        correct_predictions = sum(1 for d, l in zip(all_decoded, all_labels) if d == l)
        accuracy = (correct_predictions / len(val_dataset)) * 100
        
        print(f"Epoch [{epoch+1}/{epochs}], Loss: {avg_epoch_loss:.4f}, CER: {cer:.4f}, Validation Accuracy: {accuracy:.2f}%")

        history['loss'].append(avg_epoch_loss)
        history['accuracy'].append(accuracy)
        history['cer'].append(cer) 

    torch.save({
        'model_state_dict': model.state_dict(),
        'char_map': char_to_int
    }, 'ocr_model_custom.pth')
    print("--- Training Complete. Model saved to ocr_model_custom.pth ---")
    
    return history

def plot_training_curves(history):
    print("\n--- Generating Training Curves ---")
    
    if not history['loss'] or not history['accuracy'] or not history['cer']:
        print("History is incomplete, skipping plot generation.")
        return

    epochs_range = range(1, len(history['loss']) + 1)
    
    plt.figure(figsize=(18, 5)) 
    
    plt.subplot(1, 3, 1)
    plt.plot(epochs_range, history['loss'], label='Training Loss')
    plt.title('Training Loss')
    plt.xlabel('Epoch')
    plt.ylabel('Loss')
    plt.legend()
    
    plt.subplot(1, 3, 2)
    plt.plot(epochs_range, history['accuracy'], label='Validation Accuracy')
    plt.title('Validation Accuracy')
    plt.xlabel('Epoch')
    plt.ylabel('Accuracy (%)')
    plt.legend()
    
    plt.subplot(1, 3, 3)
    plt.plot(epochs_range, history['cer'], label='Validation CER', color='orange')
    plt.title('Validation CER')
    plt.xlabel('Epoch')
    plt.ylabel('Error Rate (0.0 - 1.0)')
    plt.legend()
    
    plt.tight_layout()
    plt.savefig('training_curves.png')
    print("Training curves saved to 'training_curves.png'")

if __name__ == '__main__':
    TRAINING_DATA_DIR = 'training_data'
    TRAINING_LABELS_CSV = 'training_data/training_labels.csv'
    
    if not all(os.path.exists(p) for p in [TRAINING_DATA_DIR, TRAINING_LABELS_CSV]):
        print("Error: Training data directory/files are missing.")
        print(f"Ensure the following exist:")
        print(f"- {TRAINING_DATA_DIR} (with images)")
        print(f"- {TRAINING_LABELS_CSV}")
    else:
        training_history = train_model(
            TRAINING_DATA_DIR, TRAINING_LABELS_CSV,
            epochs=50 
        )
        plot_training_curves(training_history)

