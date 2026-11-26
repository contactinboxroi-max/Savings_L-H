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

- את הסל ואת הסניפים עורכים ב-`grocery/config.json`.
- המחירים הם מחירי מדף, בלי מבצעים.
- מחסני השוק וויקטורי מפרסמים באתר שחוסם גישה מחוץ לישראל, ולכן הם לא נכללים כרגע.
- משתמש בספרייה [il-supermarket-scraper](https://github.com/erlichsefi/israeli-supermarket-scarpers). לרשתות שבפורטל publishedprices יש כאן גישה דרך HTTPS במקום FTP.

נתונים פיננסיים אישיים (תנועות, דפי חשבון) לא נשמרים בריפו.
