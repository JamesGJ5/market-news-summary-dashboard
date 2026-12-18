from dotenv import load_dotenv
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIResponsesModel

load_dotenv()

model = OpenAIResponsesModel("gpt-6-luna")

agent = Agent(
    model,
    model_settings={"max_tokens": 100},
)

result = agent.run_sync("Reply with exactly: Connection successful.")

print(result.output)