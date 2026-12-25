# -*- coding: utf-8 -*-
"""
৬০ দিনের কনটেন্ট পরিকল্পনা (আরিন্ধী পেজ)।

- MORNING: সকালের ৬০টি ভিডিওর বিষয় (দোকানের ধরন, বিষয়)। প্রতিদিন একটি, ক্রমানুসারে।
- NIGHT: রাতের ১২টি সিরিজ, প্রতিটিতে ৫ পর্ব = ৬০ রাত। প্রতি রাতে একটি পর্ব।

কোনো ভিডিও সফলভাবে পোস্ট হলে তবেই পরের দিনে যাওয়া হয় (history.json-এ গোনা থাকে)।
৬০ দিন শেষ হলে নিজে নিজে এআই-এর স্বাধীন মোডে চলতে থাকবে।
বদলাতে চাইলে নিচের লেখা নিজের মতো বদলে নিন, কোড বদলাতে হবে না।
"""

EPISODES = 5

# সকালের সব ভিডিওতে একই দুই দোকানি ও শিক্ষক-মামা (ছবিতে চেহারা একই থাকে)
MORNING_CAST = (
    "Rahim: simple stick-figure man, round bald head, green shirt, worried expression; "
    "Karim: simple stick-figure man, round head with short black hair, blue shirt and an orange scarf, calm smile; "
    "Uncle the teacher: older stick-figure man with round glasses and a grey tie, holds a pointer at a whiteboard; "
    "customers: plain stick-figure villagers in varied clothes"
)

# (দোকান, shop in English, বিষয়/শিক্ষা)
MORNING = [
    ("চায়ের দোকান", "tea stall", "ভিড় বেশি তবু লাভ কম, অথচ ভিড় কম দোকানির আয় বেশি: লুকানো খরচ ও অপচয়"),
    ("মুদি দোকান", "grocery shop", "বাকির খাতা ভারী হলে দোকান ছোট হয়: বাকি আদায়ের সহজ নিয়ম"),
    ("কাপড়ের দোকান", "clothes shop", "ডিসকাউন্ট দিয়ে বেশি বিক্রি, তবু লোকসান: মার্জিন বা লাভের হার হিসাব"),
    ("মোবাইল সার্ভিসিং", "mobile repair shop", "কাজ বেশি তবু টাকা কম: সময়ের দাম ধরে চার্জ ঠিক করা"),
    ("ভাজাপোড়ার দোকান", "fried snacks stall", "তেল ও কাঁচামালের অপচয় কমিয়ে লাভ বাড়ানো"),
    ("সবজির দোকান", "vegetable stall", "পচে যাওয়া সবজির লোকসান: কতটা মাল তোলা উচিত"),
    ("ফার্মেসি", "pharmacy", "স্টকে টাকা আটকে গেছে: দ্রুত চলা ও ধীর চলা মালের হিসাব, মেয়াদ"),
    ("স্টেশনারি দোকান", "stationery shop", "ছোট জিনিসে বড় লাভ: কম্বো প্যাক সাজানো"),
    ("সেলুন", "barber shop", "ফাঁকা সময়ে বসে থাকা: নিয়মিত কাস্টমার ও সময় ভাগ করা"),
    ("ফুলের দোকান", "flower shop", "মৌসুম বুঝে মাল তোলা, উৎসবের আগে প্রস্তুতি"),
    ("মাছের দোকান", "fish stall", "বরফ ও ফ্রিজের খরচ, বাসি মালের ঝুঁকি কীভাবে কমাবেন"),
    ("বইয়ের দোকান", "bookshop", "ধীরে বিক্রি হওয়া বইয়ে টাকা আটকে থাকা: স্টক ঘোরানো"),
    ("জুতার দোকান", "shoe shop", "সাইজ মিলছে না, ক্রেতা ফিরে যাচ্ছে: স্টক পরিকল্পনা"),
    ("বেকারি", "bakery", "দিনের শেষে বেঁচে যাওয়া পণ্য: দাম কমাবেন না ফেলবেন, না অন্য উপায়"),
    ("ইলেকট্রনিক্স দোকান", "electronics shop", "ওয়ারেন্টি ও সার্ভিসে সুনাম: কেন একবার কেনা ক্রেতা ফিরে আসে"),
    ("ফলের দোকান", "fruit stall", "ফল পেকে যাওয়ার আগে বিক্রির কৌশল, সাজানোর নিয়ম"),
    ("দুধের দোকান", "milk shop", "ওজন ও মাপে সততা: বিশ্বাসই আসল পুঁজি"),
    ("লন্ড্রি", "laundry shop", "কাপড় হারানো বা নষ্ট হলে ঝামেলা: লিখিত নিয়ম ও রসিদ"),
    ("ছোট রেস্তোরাঁ", "small restaurant", "মেনু ছোট করে লাভ বাড়ানো, কম চলা আইটেম বাদ"),
    ("অনলাইন পেজের বিক্রেতা", "online page seller", "অর্ডার আসে, কিন্তু রিটার্ন ও ডেলিভারিতে লাভ যায়: হিসাব"),
    ("হার্ডওয়্যার দোকান", "hardware shop", "পাইকারি ও খুচরা দামের পার্থক্য কীভাবে ঠিক রাখবেন"),
    ("জেনারেল স্টোর", "general store", "দোকানের কোন তাকে বেশি বিক্রি: সাজানোর সহজ কৌশল"),
    ("কসমেটিক্সের দোকান", "cosmetics shop", "মেয়াদোত্তীর্ণ মালের ঝুঁকি: তারিখ দেখে স্টক সাজানো"),
    ("আইসক্রিম ও ঠান্ডা পানীয়ের দোকান", "ice cream and cold drinks shop", "মৌসুমি ব্যবসায় শীতে টিকে থাকার উপায়"),
    ("দর্জি", "tailor shop", "অগ্রিম নেওয়া ও সময়মতো ডেলিভারি: সুনামের চাবি"),
    ("ডিম-মুরগির দোকান", "egg and poultry shop", "দামের ওঠানামায় লোকসান এড়ানো"),
    ("চালের আড়ত", "rice wholesaler", "মূলধন আটকে যাওয়া: কখন বেশি মাল তুলবেন, কখন নয়"),
    ("ছোট ক্যাফে", "small cafe", "এক কাপের আসল খরচ বের করা, দাম ঠিক করা"),
    ("মোবাইল রিচার্জের দোকান", "mobile recharge shop", "কমিশন কম, কাজ বেশি: পাশে নতুন সেবা যোগ করা"),
    ("ফুটপাতের কিয়স্ক", "small roadside kiosk", "অল্প জায়গায় বেশি আয়: কোন জিনিস রাখবেন, কোনটা নয়"),
    ("মোটর গ্যারেজ", "motor garage", "যন্ত্রাংশ ও মজুরির হিসাব আলাদা রাখা"),
    ("ফটোকপি ও প্রিন্টের দোকান", "photocopy and print shop", "মেশিন বসে থাকে: নতুন সেবায় আয় বাড়ানো"),
    ("পাইকারি পোশাকের দোকান", "garments wholesale shop", "ক্রেতা ধরে রাখা: কথা রাখাই ব্যবসা"),
    ("মিষ্টির দোকান", "sweets shop", "উৎসবের আগে মাল তোলা ও ফেরত নেওয়ার হিসাব"),
    ("সার-বীজের দোকান", "agri inputs shop", "ধারে বিক্রি ও মৌসুমি আদায়ের পরিকল্পনা"),
    ("কাঠের ফার্নিচার", "furniture workshop", "অর্ডার নিয়ে সঠিক দাম বলা: খরচ ধরতে ভুল হলে লোকসান"),
    ("ছোট ডেলিভারি সার্ভিস", "small delivery service", "খরচ বুঝে ভাড়া নির্ধারণ, ফেরার পথের খালি গাড়ি"),
    ("খেলনার দোকান", "toy shop", "পুরনো স্টক পড়ে থাকা: ট্রেন্ড ধরে মাল তোলা"),
    ("মৌসুমি পণ্যের দোকান", "seasonal goods shop", "বর্ষার ছাতা-রেইনকোট: অফ সিজনের স্টক সামলানো"),
    ("ঘরোয়া খাবারের ব্যবসা", "home kitchen food business", "বাড়ি থেকে খাবার বিক্রিতে খরচ ও দামের হিসাব"),
    ("চশমার দোকান", "optical shop", "ফ্রেমের স্টক ও ক্রেতার ফলো-আপ"),
    ("কোচিং সেন্টার", "coaching centre", "ছাত্র ধরে রাখা: ফল ভালো হলেই সুনাম"),
    ("মাছের অ্যাকুয়ারিয়ামের দোকান", "aquarium shop", "জীবন্ত পণ্যের ঝুঁকি: যত্ন ও মৃত্যুর হিসাব"),
    ("মোবাইল এক্সেসরিজ", "mobile accessories shop", "ছোট পণ্যে নগদ টাকা ঘোরানো"),
    ("বিউটি পার্লার", "beauty parlour", "প্যাকেজ বানিয়ে নিয়মিত ক্রেতা তৈরি"),
    ("ঠেলাগাড়ির খাবার", "street food cart", "জায়গা বদলালে বিক্রি বদলায়: সময় ও লোকেশন বোঝা"),
    ("মসলার দোকান", "spice shop", "খোলা মাল বনাম প্যাকেটজাত: ওজনে লোকসান কমানো"),
    ("কুরিয়ার পয়েন্ট", "courier point", "পার্সেল হারালে ক্ষতি: নিয়ম ও বিশ্বাস"),
    ("ঋণ নিয়ে দোকান বড় করা", "shopkeeper counting loan papers", "ঋণ নেওয়ার আগে হিসাব: কিস্তি শোধ করার মতো আয় আছে কি"),
    ("মালিকের নিজের বেতন", "shop owner at his counter", "মালিক নিজের বেতন না ধরলে আসল লাভ বোঝা যায় না"),
    ("হিসাবের খাতা", "shopkeeper writing in ledger", "প্রতিদিন ১০ মিনিটের হিসাব দোকান বাঁচায়"),
    ("কর্মচারীসহ দোকান", "shop with two helpers", "কর্মচারী ধরে রাখা ও দায়িত্ব ভাগ করা"),
    ("অভিযোগ করা ক্রেতা", "angry customer at a shop counter", "রাগী ক্রেতাকে বিশ্বস্ত ক্রেতা বানানো"),
    ("পাশের প্রতিযোগী দোকান", "two competing shops side by side", "দামের যুদ্ধ না করে আলাদা হওয়া"),
    ("মোবাইল ব্যাংকিংয়ের এজেন্ট", "mobile banking agent booth", "ক্যাশ ও ই-ওয়ালেটের হিসাব আলাদা রাখা"),
    ("দোকানের সামনের সাজ", "shop front display", "আলো, সাজ ও পরিচ্ছন্নতা কীভাবে ক্রেতা টানে"),
    ("নতুন পণ্য যোগ করা", "shopkeeper adding a new product to shelf", "বড় ঝুঁকি না নিয়ে ছোট পরীক্ষা করে দেখা"),
    ("উৎসবের মৌসুম", "festival season shop", "ঈদ-পূজার আগে মূলধন ও মজুতের পরিকল্পনা"),
    ("জরুরি তহবিল", "shopkeeper with a small savings box", "বিপদে দোকান টিকিয়ে রাখতে ছোট সঞ্চয়"),
    ("৬০ দিনের সারকথা", "Rahim and Karim together at a successful shop", "সফল দোকানির ৫টি অভ্যাস: হিসাব, সততা, অপচয় কমানো, ক্রেতাকে মূল্য দেওয়া, ধৈর্য"),
]

# রাতের ১২টি সিরিজ। প্রতিটিতে characters (ইংরেজিতে, সব ছবিতে একই চেহারার জন্য) ও ৫ পর্বের রূপরেখা।
NIGHT = [
    dict(
        title="কঠিন মাটির ফুল",
        genre="গ্রামীণ পারিবারিক টানাপোড়েন",
        characters=(
            "Lin Xiaoyu: 26-year-old Chinese village woman, long black braid, faded blue cotton jacket, tired but determined eyes; "
            "Granny Wang: 60-year-old stern mother-in-law, grey hair in a bun, dark brown padded jacket; "
            "Mei: 18-year-old sister-in-law, short hair, red scarf, kind face. "
            "Setting: poor mountain village in rural China, 1980s, mud-brick houses, barren terraced hills"
        ),
        beats=[
            "স্বামী শহরে কাজ করতে গিয়ে বহুদিন ফেরেনি। শাশুড়ি লিনকে দোষ দেন, ঘরে খাবার নেই। লিন পাহাড়ের পতিত জমিতে মিষ্টি আলু লাগানোর সিদ্ধান্ত নেয়।",
            "খরায় মাটি ফেটে যায়, গ্রামবাসী ঠাট্টা করে। ননদ মেই গোপনে সাহায্য করে। লিন রাতে দূরের কুয়ো থেকে জল বয়ে আনে।",
            "ফসল ফলে। বাজারে দালাল কম দামে কিনতে চায়। লিন নিজে দাম যাচাই করে সরাসরি বিক্রি করে, গ্রামে আলোড়ন পড়ে।",
            "শহর থেকে অচেনা এক চিঠি আসে, গুজব ছড়ায় স্বামী অন্য কোথাও সংসার পেতেছে। শাশুড়ি ভেঙে পড়েন, লিন সত্য খুঁজতে শহরে যাওয়ার প্রস্তুতি নেয়।",
            "শহরে গিয়ে লিন জানে স্বামী কাজের দুর্ঘটনায় হাসপাতালে ছিল, টাকা পাঠাতে পারেনি। সে স্বামীকে নিয়ে ফেরে। শাশুড়ি ক্ষমা চান, পুরো গ্রাম লিনের আলুর ক্ষেতে একত্র হয়।",
        ],
    ),
    dict(
        title="লুকানো উত্তরাধিকারী",
        genre="আধুনিক শহর, ধনী পরিবারের রহস্য",
        characters=(
            "Chen Hao: 24-year-old Chinese young man, yellow delivery-rider jacket, short messy hair, honest face; "
            "Grandfather Chen: 70-year-old, silver hair, elegant grey tunic suit; "
            "Su Yan: 23-year-old woman, ponytail, white blouse and apron, works at a small bakery; "
            "Chen Rui: 30-year-old cousin, sharp black suit, slicked hair, cold smile. "
            "Setting: modern Chinese city, busy streets, glass office tower"
        ),
        beats=[
            "ডেলিভারি রাইডার হাও এক বৃদ্ধকে বিপদ থেকে বাঁচায়। সে জানে না তিনি শহরের সবচেয়ে বড় ব্যবসায়ী পরিবারের প্রধান।",
            "বৃদ্ধ ছদ্মবেশে হাওকে পরীক্ষা করেন। হাও কঠিন সময়েও সততা রাখে। বেকারির মেয়ে সু ইয়ান তার ভালো বন্ধু হয়।",
            "কাজিন রুই টের পায় হাওই পরিবারের হারিয়ে যাওয়া নাতি। সে হাওকে বদনাম করতে ষড়যন্ত্র করে।",
            "চুরির মিথ্যা অভিযোগে হাওয়ের চাকরি যায়। সবাই মুখ ফিরিয়ে নেয়, শুধু সু ইয়ান তার পাশে থাকে।",
            "সিসি ক্যামেরা ও সু ইয়ানের সাক্ষ্যে সত্য বেরোয়। দাদু পরিচয় জানান। হাও ক্ষমতা নেওয়ার আগে সততার শর্ত রাখে, রুই ক্ষমা চায়।",
        ],
    ),
    dict(
        title="সুতোর শপথ",
        genre="নারীর লড়াই, ১৯৯০-এর দশকের কারখানা",
        characters=(
            "Zhao Meiling: 32-year-old Chinese woman, neat bob haircut, simple navy work jacket, calm strong gaze; "
            "Manager Gu: 45-year-old plump man, round glasses, grey suit, sly smile; "
            "Little Bao: 8-year-old boy, school uniform with red neckerchief; "
            "Master Fu: 65-year-old old tailor, white beard, black cloth cap. "
            "Setting: 1990s small-town Chinese clothing factory and old street market"
        ),
        beats=[
            "মেইলিং দক্ষ দর্জি, কিন্তু ম্যানেজার গু তার নকশা নিজের নামে বিক্রি করে। মিথ্যা দোষ দিয়ে মেইলিংকে চাকরি থেকে তাড়ানো হয়।",
            "ছেলে বাওয়ের স্কুলের ফি নেই। মেইলিং রাস্তার ধারে সেলাইয়ের ছোট ঠেলা বসায়। বৃদ্ধ ফু মাস্টার তাকে নতুন কৌশল শেখান।",
            "তার নকশা শহরে জনপ্রিয় হয়। গু ভয় পেয়ে লোক দিয়ে তার কাপড় নষ্ট করায়।",
            "ফ্যাশন মেলায় অংশ নেওয়ার আগের রাতে সব কাপড় হারিয়ে যায়। ফু মাস্টার ও প্রতিবেশীরা রাতভর মিলে নতুন করে সেলাই করে দেয়।",
            "মেলায় মেইলিংয়ের আসল নকশা আর গুর চুরি দুটোই ধরা পড়ে। সে নিজের কারখানা পায়। গুকে ফল ভোগ করতে হয়, কিন্তু মেইলিং তাকে সৎ কাজে ফেরার সুযোগ দেয়।",
        ],
    ),
    dict(
        title="রাজদরবারের বাঁশি",
        genre="ঐতিহাসিক রাজপ্রাসাদ, ষড়যন্ত্র",
        characters=(
            "Ling Yue: 20-year-old young woman in a light green hanfu, jade hairpin, carries a bamboo flute; "
            "Prince Wei: 27-year-old tall man, dark blue embroidered robe, thoughtful eyes; "
            "Minister Cao: 55-year-old, red official robe, thin moustache, cold eyes; "
            "Eunuch Sun: 50-year-old, grey robe, nervous look. "
            "Setting: ancient Chinese imperial palace, Tang-dynasty style, lanterns, red pillars"
        ),
        beats=[
            "গরিব বাঁশিবাদক লিং ইউয়ে রাজপ্রাসাদে বাজানোর সুযোগ পায়। এক রাতে সে মন্ত্রী কাওয়ের গোপন আলাপ শুনে ফেলে: রাজকুমার ওয়েইকে সরানোর চক্রান্ত।",
            "লিং কাউকে বলতে পারে না। সে বাঁশির সুরের ছলে রাজকুমারকে ইঙ্গিত দেয়। রাজকুমার কৌতূহলী হন।",
            "মন্ত্রী লিংকে সন্দেহ করে মিথ্যা অপরাধে তাকে বন্দি করায়।",
            "রাজকুমার গোপনে লিংকে মুক্ত করেন। দুজনে মিলে চক্রান্তের প্রমাণ খোঁজেন, মন্ত্রীর গোপন হিসাবের খাতার সন্ধান পান।",
            "রাজসভায় বাঁশির সুরের ইশারায় প্রমাণ প্রকাশ পায়। মন্ত্রী ধরা পড়ে। লিং রাজপ্রাসাদের সঙ্গীতশিক্ষিকা হয়।",
        ],
    ),
    dict(
        title="শেষ ট্রেনের চিঠি",
        genre="নরম ভালোবাসা, স্মৃতি",
        characters=(
            "Xu Ning: 27-year-old woman, shoulder-length hair, beige trench coat, gentle bookish look; "
            "Lu Chen: 29-year-old man, dark coat and scarf, railway station staff, quiet kind eyes; "
            "Xu Ning's mother: 55-year-old, grey cardigan, warm smile. "
            "Setting: small old railway station in northern China in autumn, falling yellow leaves"
        ),
        beats=[
            "শু নিং প্রতি শরতে ছোট স্টেশনের চিঠির বাক্সে মৃত বাবার উদ্দেশে একটি চিঠি রেখে যায়। স্টেশনকর্মী লু চেন নিঃশব্দে চিঠিগুলো যত্নে তুলে রাখে।",
            "একদিন লু চেন একটি উত্তর লিখে রেখে যায়। শু নিং অবাক হয়ে জানতে চায়, কে লিখেছে।",
            "দুজনের দেখা হয়। লু চেন জানায় সে শু নিংয়ের বাবার পুরনো সহকর্মীর ছেলে। বাবার এক অসমাপ্ত স্বপ্নের কথা বেরিয়ে আসে।",
            "স্টেশন বন্ধ হওয়ার ঘোষণা আসে। শু নিং ও লু চেন স্টেশন বাঁচাতে স্থানীয়দের কাছ থেকে স্মৃতির চিঠি সংগ্রহ করতে শুরু করে।",
            "চিঠির সংগ্রহ খবরে আসে, স্টেশন ঐতিহ্য হিসেবে রক্ষা পায়। শেষ ট্রেন ছাড়ার আগে শু নিং লু চেনকে নিজের লেখা চিঠি দেয়।",
        ],
    ),
    dict(
        title="চায়ের ঘরের মেয়ে",
        genre="রান্না ও পারিবারিক ব্যবসা",
        characters=(
            "Tang Wen: 21-year-old Chinese girl, apron over cream blouse, hair in two buns, flour on her cheek; "
            "Master Tang: 58-year-old father, bald, thick eyebrows, white chef coat, tired smile; "
            "Chef Jin: 28-year-old rival, arrogant, black chef jacket, gold watch. "
            "Setting: small family tea-house and dumpling restaurant in an old Chinese town"
        ),
        beats=[
            "বাবার ছোট চায়ের ঘর ঋণে ডুবে আছে। ওয়েন গোপনে নতুন স্বাদের ডাম্পলিং বানাতে শুরু করে।",
            "ওয়েনের নতুন খাবার প্রথমে কেউ কেনে না। এক বৃদ্ধ খদ্দের বলেন, খাবারে ঘরের স্মৃতি নেই। ওয়েন দাদির পুরনো রেসিপি খুঁজে বের করে।",
            "খাবারের সুনাম ছড়ায়। প্রতিদ্বন্দ্বী শেফ জিন ঈর্ষায় তাদের সরবরাহকারীকে হাত করে নেয়।",
            "শহরের রান্নার প্রতিযোগিতার আগের রাতে বাবা অসুস্থ হন। ওয়েন একা প্রতিযোগিতায় যাবে কি না দ্বিধায় পড়ে।",
            "ওয়েন দাদির রেসিপি দিয়ে প্রতিযোগিতায় জেতে। জিন হারলেও পরে শিখতে চায়। ঋণ শোধ হয়, চায়ের ঘর আবার জমে ওঠে।",
        ],
    ),
    dict(
        title="পাহাড়ি ডাক্তার",
        genre="মানবিক, দুর্গম গ্রাম",
        characters=(
            "Shen Qing: 28-year-old woman village doctor, white coat over green sweater, carries a medicine bag, hair tied back; "
            "Headman Pei: 62-year-old, weathered face, straw hat, grey jacket; "
            "Dr. Hao: 35-year-old city doctor, glasses, crisp white coat; "
            "Little Tian: 10-year-old girl, patched pink jacket, pale face. "
            "Setting: remote misty mountain village clinic in China"
        ),
        beats=[
            "ডাক্তার শেন চিং পাহাড়ি গ্রামের একমাত্র ক্লিনিক চালায়। ছোট্ট তিয়ানের জ্বর বাড়তে থাকে, কিন্তু হাসপাতাল অনেক দূরে।",
            "বরফ-ঝড়ে রাস্তা বন্ধ হয়ে যায়। চিং স্থানীয় ঔষধি গাছ আর নিজের জ্ঞান দিয়ে তিয়ানকে সামলায়।",
            "শহর থেকে ডাক্তার হাও আসেন ক্লিনিক বন্ধ করার আদেশ নিয়ে। প্রথমে দুজনের বিরোধ হয়।",
            "গ্রামে রোগ ছড়িয়ে পড়ে। হাও চিংয়ের কাজ দেখে বোঝেন, দুজনে মিলে রোগী সামলাতে থাকেন।",
            "ক্লিনিক সরকারি স্বীকৃতি পায়, হাও কিছুদিনের জন্য থেকে যান। তিয়ান সুস্থ হয়ে স্কুলে ফেরে।",
        ],
    ),
    dict(
        title="ভাঙা উঠোনের আলো",
        genre="ভাইবোনের মিলন, পারিবারিক আবেগ",
        characters=(
            "Gao Jun: 30-year-old eldest brother, broad shoulders, worn grey work jacket, short hair; "
            "Gao Li: 24-year-old sister, long hair, thin, light yellow sweater; "
            "Gao Bo: 19-year-old youngest brother, student, glasses, white shirt; "
            "Grandma Gao: 75-year-old, white hair, round kind face, dark floral jacket. "
            "Setting: old family courtyard house in a Chinese town"
        ),
        beats=[
            "বাবা-মায়ের মৃত্যুর পর তিন ভাইবোন আলাদা শহরে ছড়িয়ে গেছে। দাদি অসুস্থ হলে চিঠি পেয়ে সবাই পুরনো উঠোনে ফেরে।",
            "পুরনো অভিমান সামনে আসে। জুন ভাবে লি স্বার্থে বাড়ি ছেড়েছিল, লি ভাবে জুন কখনো তাকে বোঝেনি।",
            "বো গোপনে দাদির ওষুধের টাকা জোগাড় করতে কাজ করছে, পড়াশোনা ফেলে। কেউ তা জানে না।",
            "বাড়ি বিক্রির এক প্রস্তাব আসে। দাদি রাজি নন, কিন্তু টাকার দরকার। ভাইবোনেরা তর্কে জড়ায়।",
            "দাদি পুরনো সিন্দুক থেকে বাবা-মায়ের শেষ চিঠি দেন। তিন ভাইবোন একসাথে বাড়ি রক্ষা করে, উঠোনে হাসি ফেরে।",
        ],
    ),
    dict(
        title="রেশম পথের সৎ বণিক",
        genre="ঐতিহাসিক বাণিজ্য-যাত্রা",
        characters=(
            "Yu Chen: 25-year-old young merchant, dark brown traveling robe with grey fur collar, earnest eyes; "
            "Merchant Rong: 55-year-old plump rich man, purple silk robe, jade ring, smug smile; "
            "Shuang: 22-year-old caravan guide's daughter, riding clothes, long braid, sun-tanned, practical. "
            "Setting: ancient Silk Road, desert caravan, camels, mountain pass, bustling market"
        ),
        beats=[
            "তরুণ ব্যবসায়ী ইউ চেন প্রথমবার রেশমের কাফেলা নিয়ে দীর্ঘ যাত্রায় বেরোয়। অভিজ্ঞ বণিক রং তাকে নকল মাল গছাতে চায়।",
            "মরুঝড়ে কাফেলা পথ হারায়। গাইডের মেয়ে শুয়াং পথ চেনায়। ইউ চেন নিজের জল ভাগ করে নেয়।",
            "বাজারে রংয়ের চালাকি ধরা পড়ে। রং উল্টো ইউয়ের মালে ভেজাল মিশিয়ে তাকে বদনাম করে।",
            "কেউ আর ইউয়ের মাল কিনতে চায় না। শুয়াং ও সহযাত্রীরা সাক্ষী হয়, কিন্তু কেউ বিশ্বাস করে না।",
            "এক বিদেশি ক্রেতা সব মাল নিজে পরীক্ষা করে ইউয়ের সততা প্রমাণ করে। রং ধরা পড়ে। ইউ ও শুয়াং নতুন কাফেলা গড়ে।",
        ],
    ),
    dict(
        title="দ্বিতীয় সুযোগের নুডলস",
        genre="নতুন শুরু, প্রতিবেশীর ভালোবাসা",
        characters=(
            "Wu Hua: 34-year-old woman, short permed hair, plain white apron over grey sweater, tired but warm smile; "
            "Auntie Zhou: 60-year-old neighbor, round, cheerful, floral shirt; "
            "Little Dou: 6-year-old boy, big eyes, blue jacket; "
            "Landlord Qian: 50-year-old thin man, dark coat, impatient look. "
            "Setting: narrow old street noodle shop in a Chinese town, steam and paper lanterns"
        ),
        beats=[
            "ব্যবসায় ব্যর্থ হয়ে হুয়া ছেলে ডৌকে নিয়ে নিজের শহরে ফেরে। বন্ধ পড়ে থাকা বাবার নুডলস দোকান আবার খোলার সিদ্ধান্ত নেয়।",
            "প্রথম দিন একজনও ক্রেতা নেই। আন্টি ঝৌ বিনা পয়সায় খেয়ে সবাইকে বলে বেড়ান।",
            "দোকান জমে ওঠে। বাড়িওয়ালা চিয়েন ভাড়া তিনগুণ করতে চায়।",
            "ভাড়ার টাকা জোগাড় নিয়ে হুয়া দিশেহারা হয়। এই সময় ডৌ অসুস্থ হয়ে পড়ে।",
            "প্রতিবেশীরা একজোট হয়ে পাশে দাঁড়ায়। বাড়িওয়ালা নিজের ভুল বোঝে। দোকান পাড়ার প্রাণ হয়ে ওঠে।",
        ],
    ),
    dict(
        title="মুখোশের আড়ালে",
        genre="অফিস, ছদ্মবেশ ও সততা",
        characters=(
            "Fang Yu: 27-year-old woman, plain grey office cardigan, big round glasses, low ponytail, quiet look; "
            "Director Han: 40-year-old tall man, tailored black suit, cold but fair expression; "
            "Qiao: 26-year-old cheerful colleague, bright orange blazer; "
            "Manager Ma: 50-year-old balding man, shiny tie, flattering smile. "
            "Setting: modern Chinese office, open workspace, city skyline through windows"
        ),
        beats=[
            "নতুন কর্মী ফাং ইউ সবার ছোট কাজ করে। আসলে সে কোম্পানির মালিকের মেয়ে, ভেতরের দুর্নীতি খুঁজতে ছদ্মবেশে এসেছে।",
            "ম্যানেজার মা সবার কৃতিত্ব নিজের নামে নেয়। সহকর্মী কিয়াও ফাংকে সতর্ক করে।",
            "ফাং হিসাবের গরমিল ধরে ফেলে। ডিরেক্টর হান তাকে সন্দেহ করেন।",
            "ভুল ফাইলের অভিযোগে ফাংকে ফাঁসানো হয়। হান গোপনে তার পক্ষে প্রমাণ খুঁজতে থাকেন।",
            "বোর্ড মিটিংয়ে ফাং নিজের পরিচয় জানায়। ম্যানেজার মা বরখাস্ত হয়। হান ও ফাং সততার নতুন নিয়ম চালু করে।",
        ],
    ),
    dict(
        title="বৃষ্টির শহরের শিক্ষিকা",
        genre="শিক্ষা ও সাহস, পুরনো দিনের শহর",
        characters=(
            "Teacher Bai: 29-year-old woman, simple blue cotton dress, round glasses, notebooks in her arms, kind eyes; "
            "Principal Gong: 58-year-old, grey hair, conservative dark tunic; "
            "Xiao Mei: 12-year-old girl, two short braids, patched school uniform, bright curious eyes; "
            "Chairman Zhu: 50-year-old wealthy landlord, brown silk jacket, stern face. "
            "Setting: rainy small Chinese town in the 1930s, old school building with a leaking roof"
        ),
        beats=[
            "তরুণী শিক্ষিকা বাই গ্রামের জীর্ণ স্কুলে পড়াতে আসে। বহু মেয়েকে পরিবার স্কুলে পাঠায় না।",
            "ছাত্রী শিয়াও মেই পড়তে চায়, কিন্তু বাবা তাকে কাজে লাগাতে চায়। বাই তার বাবার কাছে গিয়ে বোঝায়।",
            "বর্ষায় স্কুলের ছাদ ভেঙে পড়ে। চেয়ারম্যান ঝু স্কুলের জমি নিতে চায়।",
            "বাই গ্রামবাসীর কাছ থেকে চাঁদা তোলে। চেয়ারম্যান ভয় দেখায়, বাইকে বরখাস্তের হুমকি দেয়।",
            "শিয়াও মেইয়ের প্রবন্ধ জেলার প্রতিযোগিতায় প্রথম হয়। এতে সাহায্য আসে, স্কুল নতুন ছাদ পায়।",
        ],
    ),
]

assert len(MORNING) == 60, len(MORNING)
assert len(NIGHT) == 12, len(NIGHT)
assert all(len(s["beats"]) == EPISODES for s in NIGHT)
