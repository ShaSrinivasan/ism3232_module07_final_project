# main.py
# Author: Sharath Srinivasan

from agent import SupportChatbot
from database import (
    all_team_ratings,
    approve_request,
    create_tables,
    reject_request,
    waiting_requests,
)
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from ollama_model import OllamaModel
from settings import DB_FILE, INSTRUCTIONS, MODEL_NAME
from tools import GridironTools

create_tables(DB_FILE)
model = FallbackModel(OllamaModel(MODEL_NAME), KeywordModel())
bot = SupportChatbot("CJ", INSTRUCTIONS, GridironTools(DB_FILE), model)

print("Type a message, or type quit to stop.")
user_message = input("You: ")
while user_message != "quit":
    print(f"{bot.name}: {bot.respond(user_message)}")
    user_message = input("You: ")

print(f"Messages in this conversation: {len(bot.history)}")

print("Staff review")
for request in waiting_requests(DB_FILE):
    number = request["request_id"]
    print(
        f"Request {number}: {request['target_team_season']} -> {request['proposed_payload']}"
    )
    answer = input("Approve? yes or no: ")
    if answer == "yes":
        print(approve_request(DB_FILE, number))
    elif answer == "no":
        print(reject_request(DB_FILE, number))

print("Updated team ratings")
for rating in all_team_ratings(DB_FILE):
    print(f"{rating['team_season']}: {rating['power_rating']:+.2f}")
