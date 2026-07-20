import json

path = 'c:/Users/HP/Desktop/med-web/med-yassirback/dataset/raw/manual/diseases_manual.json'
with open(path, 'r', encoding='utf-8') as f:
    data = json.load(f)

updates = {
    "PTSD":
        "flashbacks nightmares startle avoid anxiety trauma stress sleep hypervigilance avoidance",
    "Fibromyalgia":
        "pain fatigue sleep tender points fog numbness tingling stiffness headaches",
    "Parkinson Disease":
        "tremor rigidity slow movement small steps shuffling balance speech handwriting smell",
    "Multiple Sclerosis":
        "numbness tingling weakness vision balance fatigue spasticity bladder cognitive depression",
    "Herpes Zoster":
        "painful rash blisters burning one side body fever fatigue itching shingles",
    "HIV AIDS":
        "fever fatigue lymph nodes weight loss night sweats diarrhea infections candidiasis",
    "Herpes Simplex":
        "blisters tingling burning lips genitals recurrent fever sores ulcers",
    "Varicella":
        "itchy blisters fever rash red spots contagious chickenpox vesicles children",
    "Urticaria":
        "hives itching red raised patches swelling burning angioedema welts allergic",
    "Melanoma":
        "mole asymmetric border color diameter growing changing itching bleeding dark spot",
    "Sleep Apnea":
        "snoring breathing pauses sleepiness headache fatigue dry mouth concentration waking",
    "Insomnia":
        "sleep difficulty staying asleep early waking fatigue concentration irritability",
    "Burnout":
        "exhaustion fatigue cynicism work performance concentration irritability isolation",
    "Anorexia Nervosa":
        "weight loss food restriction body image fear gaining amenorrhea fatigue dizziness hair",
    "Panic Disorder":
        "panic attacks fear chest pain palpitations shortness breath sweating trembling dizziness",
    "Lung Cancer":
        "cough blood chest pain weight loss shortness breath hoarse smoker fatigue",
    "Breast Cancer":
        "lump breast hard painless nipple discharge dimpling skin changes lymph",
    "Colorectal Cancer":
        "blood stool rectal bleeding weight loss bowel change constipation diarrhea fatigue",
    "Endometriosis":
        "painful periods cramps pelvic pain intercourse infertility bleeding bowel fatigue",
    "Polycystic Ovary Syndrome":
        "irregular periods hair acne weight ovarian cysts infertility thinning insulin",
    "Menopause":
        "hot flashes night sweats irregular periods vaginal dryness mood sleep weight memory",
    "Cataract":
        "blurred cloudy vision glare halos colors reading night vision double",
    "Glaucoma":
        "vision loss tunnel peripheral eye pain pressure headache halos nausea",
    "Retinal Detachment":
        "flashes floaters shadow curtain vision loss eye emergency sudden",
    "Plantar Fasciitis":
        "heel pain morning steps stabbing foot standing exercise plantar tight calves",
    "Bell Palsy":
        "facial weakness drooping one side eye mouth drooling taste pain ear sudden",
    "Carpal Tunnel Syndrome":
        "hand numbness tingling night wrist thumb index weakness grip dropping arm",
    "Sciatica":
        "lower back pain radiating leg buttock numbness tingling shooting electric weakness",
    "Deep Vein Thrombosis":
        "leg swelling pain redness warmth calf tenderness clot embolism one leg",
    "Epistaxis":
        "nosebleed bleeding nostrils blood throat lightheadedness spontaneous hypertension",
}

updated = 0
for d in data:
    name = d['name_en']
    if name in updates:
        d['key_symptoms'] = updates[name]
        updated += 1
        print("Updated:", name)

print("\nTotal updated:", updated)

with open(path, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print("Saved.")
