# Savings L-H

כלים לחיסכון בהוצאות המשותפות של לירון והדר (יקנעם עילית).

## השוואת סל קניות (`grocery/`)

מושך את קבצי המחירים שהרשתות מחויבות לפרסם לפי חוק שקיפות המחירים, ומשווה את הסל הקבוע שלנו בין סניפים ליד יקנעם.

```bash
pip install -r requirements.txt
python grocery/fetch_prices.py      # מוריד מחירים עדכניים (grocery/raw/, לא נשמר בגיט)
python grocery/compare.py           # טבלת השוואה
python grocery/compare.py --search "טסטר"   # חיפוש ברקוד כדי להוסיף מוצר לסל
```

- את הסל ואת הסניפים עורכים ב-`grocery/config.json`. סניף עם `"local": false` (מגדל העמק) מופיע בהתראות רק כשהמבצע שם זול ב-25% לפחות ממה שיש ביקנעם.
- `watch` בקונפיג: מילות מפתח למוצרים דומים. מבצע של 25% ומעלה עליהם ביקנעם יופיע בתור הצעה.

## התראות מבצעים (`grocery/deals.py`)

```bash
python grocery/deals.py     # מבצעים על הסל + הצעות + מחיר הסל בכל סניף
```

GitHub Action (`.github/workflows/grocery-deals.yml`) רץ כל יום חמישי בבוקר. הוא פותח issue עם המבצעים של השבוע וסוגר את הקודם.
אפשר גם לקבל את ההתראה בטלגרם: יוצרים בוט דרך @BotFather, מוסיפים אותו לקבוצה משותפת, ושומרים ב-Settings → Secrets → Actions את `TELEGRAM_BOT_TOKEN` ואת `TELEGRAM_CHAT_ID`.
- מחסני השוק וויקטורי מפרסמים באתר שחוסם גישה מחוץ לישראל, ולכן הם לא נכללים כרגע.
- משתמש בספרייה [il-supermarket-scraper](https://github.com/erlichsefi/israeli-supermarket-scarpers). לרשתות שבפורטל publishedprices יש כאן גישה דרך HTTPS במקום FTP.

נתונים פיננסיים אישיים (תנועות, דפי חשבון) לא נשמרים בריפו.
