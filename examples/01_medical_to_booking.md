# Multi-turn medical conversation ending in a booking


**User:** I've been having a severe headache and fever for two days, what should I do?

**Assistant:**

```json
{
  "answer": "Hello, I am sorry to hear you are feeling unwell. Since your severe headache and fever have lasted more than 24 hours, this may indicate an infection that requires a medical examination within a day. For now, please rest, drink plenty of fluids, avoid bright light, and you can take paracetamol for the fever. Are you currently experiencing any neck stiffness, confusion, a rash that does not fade when pressed, or repeated vomiting? If you have any of those specific symptoms, please seek emergency care immediately. Otherwise, I would be happy to help you book an appointment with one of our Neurology specialists at Nile Crescent Medical Group."
}
```

**User:** No stiff neck, but I feel very tired

**Assistant:**

```json
{
  "answer": "Thank you for letting me know, and it is good that you do not have a stiff neck. However, because your severe headache and fever have lasted for two days, you should still be evaluated by a doctor within a day. Please continue to rest, drink plenty of fluids, avoid bright light, and use paracetamol to help manage the fever. If you develop any other symptoms such as confusion, a rash that does not fade when pressed, or repeated vomiting, please go to the nearest emergency department right away. I would be glad to assist you in booking an appointment with one of our Neurology specialists at Nile Crescent Medical Group."
}
```

**User:** Yes, I'd like to book

**Assistant:**

```json
{
  "action": "select_doctor",
  "prompt": "Several doctors match. Which one would you like to book with?",
  "options": [
    {
      "doctor_id": "DOC-001",
      "name": "Dr. Sarah Hassan",
      "name_ar": "د. سارة حسن",
      "specialty": "Neurology",
      "branch": "Cairo"
    },
    {
      "doctor_id": "DOC-015",
      "name": "Dr. Amr Helmy",
      "name_ar": "د. عمرو حلمي",
      "specialty": "Neurology",
      "branch": "Alexandria"
    },
    {
      "doctor_id": "DOC-021",
      "name": "Dr. Faisal Al-Qahtani",
      "name_ar": "د. فيصل القحطاني",
      "specialty": "Neurology",
      "branch": "Riyadh"
    }
  ]
}
```

**User:** Dr. Sarah please

**Assistant:**

```json
{
  "action": "book_appointment",
  "doctor_id": "DOC-001",
  "doctor_name": "Dr. Sarah Hassan",
  "doctor_name_ar": "د. سارة حسن",
  "specialty": "Neurology",
  "specialty_id": "SP-NEUR",
  "branch": "Cairo",
  "branch_id": "BR-CAI",
  "hospital": "Nile Crescent Medical Group - Cairo Branch",
  "hospital_id": "NCMG",
  "available_days": [
    "Mon",
    "Wed"
  ]
}
```
