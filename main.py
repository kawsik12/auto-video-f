import os
import urllib.request
import urllib.parse
import json

PAGE_ID = os.environ.get("FB_PAGE_ID")
TOKEN = os.environ.get("FB_PAGE_ACCESS_TOKEN")

message = "হ্যালো! এটা আরিন্ধী দে পেজ থেকে অটো পোস্ট 🤖❤️\nDay 1 - 60 Days Challenge শুরু!"

url = f"https://graph.facebook.com/v27.0/{PAGE_ID}/feed"
data = urllib.parse.urlencode({
    "message": message,
    "access_token": TOKEN
}).encode()

req = urllib.request.Request(url, data=data, method="POST")

try:
    with urllib.request.urlopen(req) as res:
        print(res.read().decode())
        print("POST SUCCESS ✅")
except Exception as e:
    print("POST FAILED ❌")
    print(e)
