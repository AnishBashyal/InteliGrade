import torch
from datasets import load_dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TrainingArguments,
)
from peft import LoraConfig
from trl import SFTTrainer
import os
import matplotlib.pyplot as plt

def plot_llm_training_curves(log_history, output_file="llm_training_curves.png"):
    train_logs = [log for log in log_history if 'loss' in log and 'epoch' in log]
    eval_logs = [log for log in log_history if 'eval_loss' in log and 'epoch' in log]

    if not train_logs or not eval_logs:
        print("Not enough log data with 'epoch' key to generate plots.")
        return

    train_epochs = [log['epoch'] for log in train_logs]
    train_losses = [log['loss'] for log in train_logs]

    eval_epochs = [log['epoch'] for log in eval_logs]
    eval_losses = [log['eval_loss'] for log in eval_logs]

    plt.figure(figsize=(10, 5))
    plt.plot(train_epochs, train_losses, label='Training Loss')
    plt.plot(eval_epochs, eval_losses, label='Validation Loss', marker='o')
    plt.title('LLM Training & Validation Loss')
    plt.xlabel('Epoch')
    plt.ylabel('Loss')
    plt.legend()
    plt.grid(True)
    plt.savefig(output_file)
    print(f"LLM training curves saved to '{output_file}'") 

def train_llm():
    # --- MODEL SWITCHED TO NON-GATED TINYLAMA ---
    base_model_id = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
    train_dataset_path = "llm_train_dataset.jsonl"
    eval_dataset_path = "llm_validation_dataset.jsonl"
    output_dir = "./tinyllama-finetuned-grading-model" 

    if not os.path.exists(train_dataset_path) or not os.path.exists(eval_dataset_path):
        print("Error: Training or validation dataset file not found.")
        print(f"Ensure '{train_dataset_path}' and '{eval_dataset_path}' exist.")
        return

    print("--- Loading Datasets ---")
    train_dataset = load_dataset("json", data_files=train_dataset_path, split="train")
    eval_dataset = load_dataset("json", data_files=eval_dataset_path, split="train")

    print(f"Loaded {len(train_dataset)} training samples and {len(eval_dataset)} validation samples.")

    compute_dtype = getattr(torch, "float16")
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=compute_dtype,
        bnb_4bit_use_double_quant=False,
    )

    print("--- Loading Base Model and Tokenizer ---")
    model = AutoModelForCausalLM.from_pretrained(
        base_model_id,
        quantization_config=bnb_config,
        device_map={"": 0}
    )
    model.config.use_cache = False
    model.config.pretraining_tp = 1

    tokenizer = AutoTokenizer.from_pretrained(base_model_id) 
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    peft_config = LoraConfig(
        lora_alpha=16,
        lora_dropout=0.1,
        r=64,
        bias="none",
        task_type="CAUSAL_LM",
    )

    training_arguments = TrainingArguments(
        output_dir=output_dir,
        num_train_epochs=3,
        per_device_train_batch_size=4,
        gradient_accumulation_steps=1,
        optim="paged_adamw_32bit",
        save_strategy="epoch",
        logging_steps=10,
        learning_rate=2e-4,
        weight_decay=0.001,
        fp16=False,
        bf16=False,
        max_grad_norm=0.3,
        max_steps=-1,
        warmup_ratio=0.03,
        group_by_length=True,
        lr_scheduler_type="constant",
        report_to="none",
        eval_strategy="epoch", 
        do_eval=True,
    )

    print("--- Initializing SFTTrainer ---")
    trainer = SFTTrainer(
        model=model,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        peft_config=peft_config,
        dataset_text_field="text", 
        max_seq_length=512,
        tokenizer=tokenizer,
        args=training_arguments,
        packing=False,
    )

    print("--- Starting Fine-Tuning ---")
    _ = trainer.train()

    print("--- Fine-Tuning Complete ---")
    trainer.model.save_pretrained(output_dir)
    tokenizer.save_pretrained(output_dir)
    print(f"Fine-tuned LLM saved to {output_dir}")

    plot_llm_training_curves(trainer.state.log_history, output_file="llm_training_curves.png")

    final_eval_logs = [log for log in trainer.state.log_history if 'eval_loss' in log]
    if final_eval_logs:
        final_eval_loss = final_eval_logs[-1]['eval_loss']
        print(f"Final Validation Loss: {final_eval_loss:.4f}")

if __name__ == '__main__':
    train_llm()
