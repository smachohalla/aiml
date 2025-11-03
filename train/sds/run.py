from transformers import AutoModelForCausalLM, AutoTokenizer
import torch

model_name = "./models/PradeepModel"  # your fine-tuned folder
tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
model = AutoModelForCausalLM.from_pretrained(model_name, device_map="cpu", torch_dtype=torch.float32, trust_remote_code=True)
print("Model and tokenizer loaded.")

def ask(question: str):
    prompt = f"Based on the training text, answer the question:\n{question}\nAnswer:"
    inputs = tokenizer(prompt, return_tensors="pt")
    outputs = model.generate(**inputs, max_new_tokens=100)
    print(tokenizer.decode(outputs[0], skip_special_tokens=True))

print("Ask a question about Pradeep:")
ask("What is the name of Pradeep's father?")
