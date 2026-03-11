import torch
import pandas as pd
import os
from PIL import Image
from torch.utils.data import Dataset
from datasets import Dataset as HFDataset
import jiwer
from transformers import (
    TrOCRProcessor,
    VisionEncoderDecoderModel,
    Seq2SeqTrainer,
    Seq2SeqTrainingArguments,
    default_data_collator,
)
import matplotlib.pyplot as plt

class HandwritingDataset(Dataset):
    def __init__(self, data, processor, img_dir):
        self.data = data
        self.processor = processor
        self.img_dir = img_dir

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        item = self.data[idx]
        if not isinstance(item, dict):
             item = dict(item)

        image_path = os.path.join(self.img_dir, item['filename'])
        if not os.path.exists(image_path):
             raise FileNotFoundError(f"Image not found: {image_path}")

        image = Image.open(image_path).convert("RGB")
        pixel_values = self.processor(images=image, return_tensors="pt").pixel_values.squeeze()

        labels = self.processor.tokenizer(item['label'], padding="max_length", max_length=64, truncation=True).input_ids
        labels = [label if label != self.processor.tokenizer.pad_token_id else -100 for label in labels]

        return {"pixel_values": pixel_values, "labels": torch.tensor(labels, dtype=torch.long)}


def compute_metrics(pred, processor):
    labels_ids = pred.label_ids.copy()
    if isinstance(pred.predictions, tuple):
        pred_ids = pred.predictions[0]
    else:
        pred_ids = pred.predictions

    labels_ids[labels_ids == -100] = processor.tokenizer.pad_token_id

    valid_cer_scores = []
    num_samples = labels_ids.shape[0]

    for i in range(num_samples):
        try:
            current_pred_ids = pred_ids[i:i+1]
            current_labels_ids = labels_ids[i:i+1]

            pred_str = processor.batch_decode(current_pred_ids, skip_special_tokens=True)
            labels_str = processor.batch_decode(current_labels_ids, skip_special_tokens=True)

            if pred_str and labels_str:
                 cer_score = jiwer.cer(labels_str[0], pred_str[0])
                 valid_cer_scores.append(cer_score)
            else:
                 valid_cer_scores.append(1.0)

        except OverflowError:
            continue
        except Exception as e:
            continue

    cer = sum(valid_cer_scores) / len(valid_cer_scores) if valid_cer_scores else 0.0
    return {"cer": cer}

def plot_training_curves(train_log_history, eval_log_history, output_file="training_curves.png"):
    train_steps = [log['step'] for log in train_log_history if 'loss' in log]
    train_losses = [log['loss'] for log in train_log_history if 'loss' in log]

    eval_steps = [log['step'] for log in eval_log_history if 'eval_cer' in log]
    eval_cers = [log['eval_cer'] for log in eval_log_history if 'eval_cer' in log]

    if not train_steps or not eval_steps:
        print("Not enough log data to generate plots.")
        return

    plt.figure(figsize=(12, 5))

    plt.subplot(1, 2, 1)
    plt.plot(train_steps, train_losses, label='Training Loss')
    plt.title('Training Loss over Steps')
    plt.xlabel('Step')
    plt.ylabel('Loss')
    plt.legend()

    plt.subplot(1, 2, 2)
    plt.plot(eval_steps, eval_cers, label='Validation CER', color='orange')
    plt.title('Validation CER over Steps')
    plt.xlabel('Step')
    plt.ylabel('CER (0.0 - 1.0)')
    plt.legend()

    plt.tight_layout()
    plt.savefig(output_file)
    print(f"Training curves saved to '{output_file}'") # 

def train():
    TRAIN_DATA_DIR = 'training_data'
    TRAIN_LABELS_CSV = 'training_data/training_labels.csv'
    BASE_MODEL = 'microsoft/trocr-base-handwritten'
    OUTPUT_MODEL_DIR = './trocr-finetuned-model'

    if not os.path.exists(TRAIN_LABELS_CSV):
        print(f"Error: Labels file not found at {TRAIN_LABELS_CSV}")
        return

    df = pd.read_csv(TRAIN_LABELS_CSV)
    df = df.dropna().astype(str)

    if 'filename' not in df.columns or 'label' not in df.columns:
        print("Error: CSV must contain 'filename' and 'label' columns.")
        return

    hf_dataset = HFDataset.from_pandas(df)
    dataset_split = hf_dataset.train_test_split(test_size=0.1)
    train_dataset_raw = dataset_split["train"]
    eval_dataset_raw = dataset_split["test"]

    print(f"Training on {len(train_dataset_raw)} samples, validating on {len(eval_dataset_raw)} samples.")

    processor = TrOCRProcessor.from_pretrained(BASE_MODEL)

    train_dataset = HandwritingDataset(train_dataset_raw, processor, TRAIN_DATA_DIR)
    eval_dataset = HandwritingDataset(eval_dataset_raw, processor, TRAIN_DATA_DIR)

    model = VisionEncoderDecoderModel.from_pretrained(BASE_MODEL)
    model.config.decoder_start_token_id = processor.tokenizer.bos_token_id
    model.config.eos_token_id = processor.tokenizer.eos_token_id
    model.config.pad_token_id = processor.tokenizer.pad_token_id
    model.config.vocab_size = model.config.decoder.vocab_size

    training_args = Seq2SeqTrainingArguments(
        output_dir=OUTPUT_MODEL_DIR,
        per_device_train_batch_size=8,
        per_device_eval_batch_size=8,
        num_train_epochs=10,
        eval_strategy="steps",
        eval_steps=20,
        logging_steps=10,
        save_steps=20,
        learning_rate=5e-5,
        load_best_model_at_end=True,
        metric_for_best_model="cer",
        greater_is_better=False,
        remove_unused_columns=False,
        predict_with_generate=True,
        report_to="none",
    )

    trainer = Seq2SeqTrainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        compute_metrics=lambda p: compute_metrics(p, processor),
        data_collator=default_data_collator,
    )

    train_result = trainer.train()

    print("--- Training Complete ---")
    trainer.save_model(OUTPUT_MODEL_DIR)
    processor.save_pretrained(OUTPUT_MODEL_DIR)
    print(f"Fine-tuned model saved to {OUTPUT_MODEL_DIR}")

    # Extract log history for plotting
    train_log_history = [log for log in trainer.state.log_history if 'loss' in log]
    eval_log_history = [log for log in trainer.state.log_history if 'eval_loss' in log]

    plot_training_curves(train_log_history, eval_log_history)

    # Display final best metric
    if trainer.state.best_metric is not None:
        print(f"Best model saved with Validation CER: {trainer.state.best_metric:.4f}")
    else:
         # Find the min CER from eval logs if best_metric wasn't populated for some reason
        all_eval_cers = [log['eval_cer'] for log in eval_log_history if 'eval_cer' in log]
        if all_eval_cers:
            print(f"Lowest Validation CER achieved during training: {min(all_eval_cers):.4f}")

if __name__ == '__main__':
    train()