# PS5-Payloads

Προσωπικός κατάλογος για το [PS5 Payload Manager του itsPLK](https://github.com/itsPLK/ps5-payload-manager), με στόχο PS5 FAT Digital Edition, firmware **13.60**. Το GitHub Actions ενημερώνει μόνο το JSON του καταλόγου. Η λήψη και η εκτέλεση στην κονσόλα γίνονται από τον χρήστη μέσω του Payload Manager.

## Προσθήκη στο Payload Manager

1. Άνοιξε τον πίνακα του Payload Manager και επίλεξε **Settings → Manage Sources → Add Source**.
2. Επικόλλησε το παρακάτω RAW URL και πάτησε **Add**.

   https://raw.githubusercontent.com/mkaek21/PS5-Payloads/main/payloads.json

Το αρχείο χρησιμοποιεί τον μορφότυπο custom repository του PLDMGR, με σταθερά IDs και SHA-256 ανά ELF. [Επίσημος οδηγός](https://github.com/itsPLK/ps5-payload-manager/blob/main/CUSTOM_REPOSITORIES.md)

## Συμβατότητα

Οι τρέχουσες εκδόσεις εμφανίζονται στο [payloads.json](payloads.json). Ο έλεγχος του αρχείου επιβεβαιώνει τη μορφή και την ακεραιότητα του ELF. Η λειτουργία σε FAT Digital 13.60 αξιολογείται από τις δοκιμές για κάθε συγκεκριμένη έκδοση και ρύθμιση.

- **ps5-mvfg:** από τη v0.9 το standalone `mvfg120.elf` υποστηρίζει απλό PS5 και Pro. Οι σημειώσεις της v0.9 αναφέρουν δοκιμές test builds σε Base PS5 13.60. [Release v0.9](https://github.com/Swordpdf/ps5-mvfg/releases/tag/v0.9)
- **LPZ-Framegen και VI-Patch:** οι δοκιμές συνδυασμών εξαρτώνται από τις εκδόσεις και τις ενεργές ρυθμίσεις. [LPZ releases](https://github.com/Lilpez/LPZ-Framegen/releases) · [VI-Patch releases](https://github.com/ZiZc3/VI-Patch/releases) · [Αναφορά σύγκρουσης](https://github.com/ZiZc3/VI-Patch/issues/115)
- **kstuff-ng:** για τη v1.04 υπάρχουν αναφορές με προβλήματα σε FAT 13.60. [Release v1.04](https://github.com/EchoStretch/kstuff-ng/releases/tag/v1.04) · [Αναφορά δοκιμής](https://github.com/EchoStretch/kstuff-ng/issues/30)
- **Garlic SaveMgr:** στη v2.0.4 η εντολή **Delete All Saves** για τίτλο σε USB μπορεί ακόμη να διαγράψει τα saves του ίδιου τίτλου από την κονσόλα. [Κώδικας v2.0.4](https://github.com/earthonion/garlic-savemgr/blob/v2.0.4/src/main.c#L9782) · [Προτεινόμενη διόρθωση](https://github.com/earthonion/garlic-savemgr/pull/38)
- **nexHEN:** ο κατάλογος χρησιμοποιεί το επίσημο `nexHEN-PS5.elf`. Υπάρχουν αναφορές λειτουργίας της v1.00 σε 13.60 με περιορισμούς σε επιμέρους λειτουργίες. Η σταθερότητα σε FAT Digital 13.60 παραμένει ανεπιβεβαίωτη. [Επίσημος οδηγός](https://github.com/ItsJokerZz/nexHEN#getting-started) · [Αναφορά για φακέλους](https://github.com/ItsJokerZz/nexHEN/issues/33)

## Ενημερώσεις

Το workflow **Update payload catalog** ελέγχει τα 30 πιο πρόσφατα releases κάθε upstream κάθε 12 ώρες, στις 00:17 και 12:17 UTC. Για άμεσο έλεγχο, άνοιξε **Actions → Update payload catalog → Run workflow** στον κλάδο **main**. Το αποτέλεσμα για κάθε payload εμφανίζεται στο **Summary**.

Η νεότερη αριθμημένη έκδοση κάθε επίσημου αποθετηρίου δημοσιεύεται αυτόματα, χωρίς χειροκίνητη έγκριση, εφόσον περιλαμβάνει το αναμενόμενο ELF και το SHA-256 του αρχείου συμφωνεί με το digest του GitHub. Το workflow παραλείπει drafts και εκδόσεις που το GitHub έχει σημάνει ως prerelease. Εκδόσεις με την ένδειξη Beta στις σημειώσεις τους ακολουθούν τη σήμανσή τους στο GitHub.

Αν αποτύχει η λήψη ή η επαλήθευση μιας έκδοσης, διατηρείται η προηγούμενη εγγραφή για αυτό το payload. Οι άλλες επαληθευμένες ενημερώσεις μπορούν να δημοσιευτούν στον ίδιο έλεγχο. Αλλαγή του ELF στο ίδιο tag και υποβάθμιση έκδοσης απορρίπτονται.

## Τοπικοί έλεγχοι

Με Python 3.10+ και χωρίς πρόσθετες βιβλιοθήκες:

```sh
python3 -m unittest discover -s tests
python3 scripts/update_catalog.py --check
python3 scripts/update_catalog.py
```

Το `--check` εκτελείται εκτός δικτύου. Η τελευταία εντολή χρησιμοποιεί το GitHub API και ελέγχει τα ELF, χωρίς να τα εκτελεί. Προαιρετικά αναγνωρίζει τη μεταβλητή περιβάλλοντος `GH_TOKEN` για το API.
