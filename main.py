from langchain_ollama import ChatOllama

def main():
    llm = ChatOllama(
        model = "qwen3.5:2b",
        temperature = 0.3,
    )

    prompt = "Explain what an AI agent is in two simple sentences."
    print("sending the prompt to qwen...\n")
    response = llm.invoke(prompt)
    print("response:")
    print(response.content)

if __name__ =="__main__":
    main()