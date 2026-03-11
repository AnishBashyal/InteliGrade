import torch
import torch.nn as nn
from torchvision import transforms
from PIL import Image
import os
import itertools
import sys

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

def decode_output(output_tensor, int_to_char_map):
    pred_indices = torch.argmax(output_tensor, dim=2) 
    decoded_texts = []
    for indices in pred_indices:
        grouped = [key for key, _ in itertools.groupby(indices)]
        decoded = "".join([int_to_char_map[int(k)] for k in grouped if k != 0])
        decoded_texts.append(decoded)
    return decoded_texts

def predict_on_image(model, image_path, transform, int_to_char, device):
    try:
        image = Image.open(image_path).convert('L')
    except FileNotFoundError:
        print(f"Error: Image not found at {image_path}")
        return None
    except Exception as e:
        print(f"Error opening image {image_path}: {e}")
        return None

    image = transform(image).unsqueeze(0).to(device)

    with torch.no_grad():
        output = model(image)
        decoded = decode_output(output, int_to_char)
        return decoded[0]

def main():
    VAL_DATA_DIR = 'validation_data' 
    MODEL_PATH = 'ocr_model_custom.pth'
    
    if not os.path.exists(MODEL_PATH):
        print(f"Error: Model file not found at '{MODEL_PATH}'.")
        print("Please run 'train_ocr.py' first to train and save the model.")
        sys.exit(1)
        
    if not os.path.exists(VAL_DATA_DIR):
        print(f"Error: Validation directory not found at '{VAL_DATA_DIR}'.")
        sys.exit(1)

    print(f"--- Loading model from {MODEL_PATH} ---")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    try:
        checkpoint = torch.load(MODEL_PATH, map_location=device)
        char_map = checkpoint['char_map']
        model_weights = checkpoint['model_state_dict']
    except Exception as e:
        print(f"Error loading model checkpoint: {e}")
        sys.exit(1)

    int_to_char = {i: char for char, i in char_map.items()}
    num_chars = len(char_map)
    
    model = SimpleCRNN(num_chars).to(device)
    model.load_state_dict(model_weights)
    model.eval()
    
    transform = transforms.Compose([
        transforms.Resize((32, 128)),
        transforms.ToTensor(),
        transforms.Normalize((0.5,), (0.5,))
    ])

    print(f"--- Running Final Test on all validation_data images ---")
    test_images = [f for f in os.listdir(VAL_DATA_DIR) if f.endswith(('.png', '.jpg', '.jpeg'))]
    
    if not test_images:
        print(f"No test images found in '{VAL_DATA_DIR}'.")
    else:
        for img_name in test_images:
            image_path = os.path.join(VAL_DATA_DIR, img_name)
            prediction = predict_on_image(model, image_path, transform, int_to_char, device)
            if prediction is not None:
                print(f"Prediction for '{img_name}': {prediction}")

if __name__ == '__main__':
    main()
