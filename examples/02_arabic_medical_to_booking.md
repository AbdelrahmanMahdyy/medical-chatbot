# Arabic conversation: symptoms, then booking at a named branch


**User:** عندي طفح جلدي وحكة في إيدي من ٣ أيام

**Assistant:**

```json
{
  "answer": "أهلاً بك في مجموعة الهلال النيلي الطبية، وسلامتك ألف سلامة. الطفح الجلدي والحكة غالباً ما ينتجان عن الحساسية، أو التعرض لمواد مهيجة للجلد، أو جفاف البشرة. يُنصح بتجنب استخدام أي صابون أو منتجات جديدة، وتطبيق مرطب خالٍ من العطور مع كمادات باردة لتهدئة المنطقة، كما يمكن لمضادات الهيستامين أن تساعد في تخفيف الحكة. هل تلاحظ ظهور أي فقاعات أو انتشار سريع للطفح في مناطق أخرى؟ إذا استمر الطفح لأكثر من أسبوع أو ازداد سوءاً فمن المهم استشارة الطبيب، ويسعدني جداً أن أساعدك في حجز موعد مع أخصائي الأمراض الجلدية في الفرع الأقرب لك."
}
```

**User:** ايوه عايز أحجز في فرع إسكندرية

**Assistant:**

```json
{
  "action": "book_appointment",
  "doctor_id": "DOC-014",
  "doctor_name": "Dr. Sarah Ibrahim",
  "doctor_name_ar": "د. سارة إبراهيم",
  "specialty": "Dermatology",
  "specialty_id": "SP-DERM",
  "branch": "Alexandria",
  "branch_id": "BR-ALX",
  "hospital": "Nile Crescent Medical Group - Alexandria Branch",
  "hospital_id": "NCMG",
  "available_days": [
    "Sat",
    "Mon",
    "Wed"
  ]
}
```
