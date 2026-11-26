# Savings L-H

כלים לחיסכון בהוצאות המשותפות של לירון והדר (יקנעם עילית).

## השוואת סל קניות (`grocery/`)

מושך את קבצי המחירים והמבצעים שהרשתות מחויבות לפרסם לפי חוק שקיפות המחירים, ומשווה את הסל הקבוע שלנו בין סניפים ליד יקנעם.

```bash
pip install -r requirements.txt
python grocery/fetch_prices.py      # מוריד מחירים ומבצעים עדכניים (grocery/raw/, לא נשמר בגיט)
python grocery/compare.py           # טבלת השוואה של מחירי מדף
python grocery/compare.py --search "טסטר"   # חיפוש ברקוד כדי להוסיף מוצר לסל
python grocery/deals.py             # מבצעים על הסל + הצעות + מחיר הסל בכל סניף
```

- את הסל ואת הסניפים עורכים ב-`grocery/config.json`. סניף עם `"local": false` (מגדל העמק) מופיע בהתראות רק כשהמבצע שם זול ב-25% לפחות ממה שיש ביקנעם.
- `watch` בקונפיג: מילות מפתח למוצרים דומים. מבצע של 25% ומעלה עליהם ביקנעם יופיע בתור הצעה.
- מחסני השוק וויקטורי מפרסמים באתר שחוסם גישה מחוץ לישראל, ולכן הם לא נכללים כרגע.
- מבוסס על [il-supermarket-scraper](https://github.com/erlichsefi/israeli-supermarket-scarpers), אבל ניגש ישירות ב-HTTPS לשופרסל ולפורטל publishedprices (רמי לוי, סטופמרקט, אושר עד ועוד), ולכן לא צריך את הספרייה עצמה.

## התראה שבועית

GitHub Action (`.github/workflows/grocery-deals.yml`) רץ כל יום חמישי בבוקר. הוא פותח issue עם המבצעים של השבוע וסוגר את הקודם.
אפשר גם לקבל את ההתראה בטלגרם: יוצרים בוט דרך @BotFather, מוסיפים אותו לקבוצה משותפת, ושומרים ב-Settings → Secrets → Actions את `TELEGRAM_BOT_TOKEN` ואת `TELEGRAM_CHAT_ID`.

נתונים פיננסיים אישיים (תנועות, דפי חשבון) לא נשמרים בריפו.
