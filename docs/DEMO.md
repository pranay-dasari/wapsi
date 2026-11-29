# Demo script (under 3 minutes)

## Before you start

- Start with empty history (this erases earlier records and videos):
  `docker compose down -v`, then `docker compose up --build`
- Open http://localhost:8000 in Chrome. Allow microphone and camera once, beforehand.
- Have a shirt or kurta to hold up. Turn the speaker volume on.
- If the mic mishears, type the sentence instead and say so.

## Script

| Time | Do | Say |
|---|---|---|
| 0:00 | Show the screen | "Small clothing sellers get returns every day. When there is a dispute, they often have no record. WAPSI makes one by voice." |
| 0:20 | Point at the yellow banner at the top | "No AI key here. It says so: these are keyword rules, not AI." |
| 0:30 | Tap the cotton kurta (WP-101). Tap **Record video**, then **Speak inspection**. Hold up the item | Speak: **"Item sahi hai, collar pe stain hai"** |
| 0:55 | Stop both. Tap **Check inspection**. Let the read-back play | "Stain on the collar, right item, so it proposes a claim draft. The video is proof only. It is not analysed." |
| 1:15 | Tap **Speak correction**, then **Apply correction** | Speak: **"Stain nahi, dhaaga nikla hai"** |
| 1:35 | Show the new result | "Now it is a loose thread. The rules don't cover that, so a person must check." |
| 1:45 | Tap **Reject** | "Nothing is final until I decide." |
| 1:55 | Tap the formal shirt (WP-102). Type or speak, then **Check inspection** | **"Item sahi hai, tag missing hai"** |
| 2:15 | Tap **Approve** | "Claim draft saved. Note what it says: no claim was filed anywhere." |
| 2:25 | In history, open the cotton kurta record and play the video. Tap the formal shirt (WP-102) again | "The record and its proof. And the same order cannot be approved twice." |
| 2:45 | Finish | "Sample orders, keyword rules by default, an optional model that only suggests, and a human always decides." |

## Backup lines (all type correctly)

| Type this | Result |
|---|---|
| Item sahi hai, koi defect nahi | Restock |
| Wrong colour aaya hai | Claim draft |
| Collar pe stain hai, tag missing hai | Manual review: right item not stated |
| आइटम सही है, कॉलर पर दाग है | Claim draft |
