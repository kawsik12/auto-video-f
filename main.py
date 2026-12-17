import os
import requests

PAGE_ID = os.environ.get("FB_PAGE_ID")
TOKEN = os.environ.get("FB_PAGE_ACCESS_TOKEN")

message = "হ্যালো! এটা আরিন্ধী দে পেজ থেকে অটো পোস্ট 🤖❤️\nDay 1 - 60 Days Challenge শুরু!"

url = f"https://graph.facebook.com/v27.0/{PAGE_ID}/feed"
data = {
    "message": message,
    "access_token": TOKEN
}

r = requests.post(url, data=data)
print(r.text)

if r.status_code == 200:
    print("POST SUCCESS ✅")
else:
    print("POST FAILED ❌")
