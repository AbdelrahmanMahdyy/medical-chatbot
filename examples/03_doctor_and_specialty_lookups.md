# Asking about doctors, specializations and branches


**User:** Who are the cardiologists at the Riyadh branch?

**Assistant:**

```json
{
  "action": "list_doctors",
  "specialty": "Cardiology",
  "specialty_id": "SP-CARD",
  "branch": "Riyadh",
  "branch_id": "BR-RUH",
  "doctors": [
    {
      "doctor_id": "DOC-019",
      "name": "Dr. Khalid Al-Mansouri",
      "name_ar": "د. خالد المنصوري",
      "specialty": "Cardiology",
      "branch": "Riyadh"
    },
    {
      "doctor_id": "DOC-020",
      "name": "Dr. Layla Nasser",
      "name_ar": "د. ليلى ناصر",
      "specialty": "Cardiology",
      "branch": "Riyadh"
    }
  ]
}
```

**User:** What specializations are available at the Alexandria branch?

**Assistant:**

```json
{
  "action": "list_specializations",
  "branch": "Alexandria",
  "branch_id": "BR-ALX",
  "specializations": [
    "Cardiology",
    "Neurology",
    "Orthopedics",
    "Dermatology",
    "Pediatrics",
    "Internal Medicine"
  ],
  "specializations_ar": [
    "أمراض القلب",
    "طب الأعصاب",
    "جراحة العظام",
    "الأمراض الجلدية",
    "طب الأطفال",
    "الباطنة"
  ]
}
```

**User:** ما هي فروعكم؟

**Assistant:**

```json
{
  "action": "list_branches",
  "hospital_group": "Nile Crescent Medical Group",
  "branches": [
    {
      "branch_id": "BR-CAI",
      "name": "Cairo",
      "name_ar": "القاهرة",
      "country": "Egypt",
      "address": "90 Teseen St, New Cairo",
      "phone": "+20 2 2611 0000"
    },
    {
      "branch_id": "BR-ALX",
      "name": "Alexandria",
      "name_ar": "الإسكندرية",
      "country": "Egypt",
      "address": "14 Fouad St, Downtown Alexandria",
      "phone": "+20 3 4870 0000"
    },
    {
      "branch_id": "BR-RUH",
      "name": "Riyadh",
      "name_ar": "الرياض",
      "country": "Saudi Arabia",
      "address": "King Fahd Rd, Al Olaya, Riyadh",
      "phone": "+966 11 400 0000"
    },
    {
      "branch_id": "BR-DXB",
      "name": "Dubai",
      "name_ar": "دبي",
      "country": "UAE",
      "address": "Al Wasl Rd, Jumeirah, Dubai",
      "phone": "+971 4 300 0000"
    }
  ]
}
```

**User:** Book me with Dr. Omar

**Assistant:**

```json
{
  "action": "select_doctor",
  "prompt": "Several doctors match. Which one would you like to book with?",
  "options": [
    {
      "doctor_id": "DOC-002",
      "name": "Dr. Omar Farouk",
      "name_ar": "د. عمر فاروق",
      "specialty": "Cardiology",
      "branch": "Cairo"
    },
    {
      "doctor_id": "DOC-028",
      "name": "Dr. Omar Al-Rashid",
      "name_ar": "د. عمر الراشد",
      "specialty": "Cardiology",
      "branch": "Dubai"
    }
  ]
}
```
