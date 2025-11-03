from transformers import AutoTokenizer, AutoModelForCausalLM, TrainingArguments, Trainer
from datasets import Dataset
from peft import LoraConfig, get_peft_model
import torch

# Load the Phi-3 Mini model and tokenizer
model_name = "microsoft/phi-3-mini-4k-instruct"
# model_name = "microsoft/phi-2"
tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
model = AutoModelForCausalLM.from_pretrained(
    model_name,
    device_map={"": "cpu"},
    torch_dtype=torch.float32,
    trust_remote_code=True
)

# Read your text file
with open("./data/pradeep.txt", "r", encoding="utf-8") as f:
    text = f.read()

# Create a very simple dataset — pretend it’s a Q&A prompt
data = [
    {"prompt": f"Learn from the following text:\n{text}\n\nQuestion: How old is Pradeep?\nAnswer: 40 years old."},
    {"prompt": f"Learn from the following text:\n{text}\n\nQuestion: Who is Pradeep?\nAnswer: He's a middle aged person living in Pondicherry / Puducherry, India."},
    {"prompt": f"Learn from the following text:\n{text}\n\nQuestion: What is the name of the person discussed?\nAnswer: Pradeep Kumar"},
    {"prompt": f"Learn from the following text:\n{text}\n\nQuestion: Is Pradeep married?\nAnswer: Yes Pradeep is married to Hemalatha"},
    {"prompt": f"Learn from the following text:\n{text}\n\nQuestion: Where does Pradeep live?\nAnswer: Thengaithittu, Puducherry, India."},
    {"prompt": f"Learn from the following text:\n{text}\n\nQuestion: Does Pradeep have kids?\nAnswer: Yes, he has one kid named Sanat Sarang."},
    {"prompt": f"Learn from the following text:\n{text}\n\nQuestion: What is Pradeep's full name?\nAnswer: Pradeep Kumar S/o Rajamani"},
    {"prompt": f"Learn from the following text:\n{text}\n\nQuestion: Do you know about his parents?\nAnswer: Pradeep's father is Rajamani and his mother is Rani bai"},
    {"prompt": f"Learn from the following text:\n{text}\n\nQuestion: Does he have his own house?\nAnswer: Yes, Pradeep owns a house in Thengaithittu, Puducherry."},
    ]

dataset = Dataset.from_list(data)

# Tokenize
def tokenize(example):
    prompt = example["prompt"]
    inputs = tokenizer(prompt, truncation=True, padding="max_length", max_length=512)
    inputs["labels"] = inputs["input_ids"].copy()
    return inputs

tokenized_ds = dataset.map(tokenize)

# Add LoRA (parameter-efficient fine-tuning)
lora_config = LoraConfig(
    r=8,
    lora_alpha=32,
    target_modules=["qkv_proj", "o_proj"],
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM"
)

model = get_peft_model(model, lora_config)

# Training arguments
training_args = TrainingArguments(
    output_dir="./models/PradeepModel",
    per_device_train_batch_size=1,
    gradient_accumulation_steps=4,
    num_train_epochs=1,
    learning_rate=2e-4,
    fp16=True,
    logging_steps=10,
    save_steps=50,
)

# Trainer
trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=tokenized_ds,
)

# Fine-tune the model
trainer.train()

# Save the model
model.save_pretrained("./models/PradeepModel")
tokenizer.save_pretrained("./models/PradeepModel")

print("✅ Fine-tuning complete!")
