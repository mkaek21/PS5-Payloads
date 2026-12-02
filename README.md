# PS5-Payloads

Προσωπικός κατάλογος για το [PS5 Payload Manager του itsPLK](https://github.com/itsPLK/ps5-payload-manager), με στόχο PS5 FAT Digital Edition, firmware **13.60**. Το GitHub Actions ενημερώνει μόνο το JSON του καταλόγου. Η λήψη και η εκτέλεση στην κονσόλα γίνονται από τον χρήστη μέσω του Payload Manager.

## Προσθήκη στο Payload Manager

1. Άνοιξε τον πίνακα του Payload Manager και επίλεξε **Settings → Manage Sources → Add Source**.
2. Επικόλλησε το παρακάτω RAW URL και πάτησε **Add**.

   https://raw.githubusercontent.com/mkaek21/PS5-Payloads/main/payloads.json

Το αρχείο χρησιμοποιεί τον μορφότυπο custom repository του PLDMGR, με σταθερά IDs και SHA-256 ανά ELF. [Επίσημος οδηγός](https://github.com/itsPLK/ps5-payload-manager/blob/main/CUSTOM_REPOSITORIES.md)

## Τεκμηρίωση αρχικών εκδόσεων

| Payload και ELF | Αρχική έκδοση | Τεκμηρίωση για 13.60 |
| --- | --- | --- |
| ps5-mvfg (Base PS5), `baseps5.elf` | v0.4 | Το upstream ορίζει το ELF ως build για Base PS5 και περιγράφει τις απαιτήσεις για Lossless Scaling και τη μνήμη GPU. Υπάρχει αναφορά επιτυχούς επιστροφής στη v0.4 σε Base 13.60 από δοκιμή του auto-launcher. Υπάρχει επίσης ξεχωριστή δοκιμή σε FAT 13.60 με προσαρμοσμένο παλαιότερο build. [Release](https://github.com/Swordpdf/ps5-mvfg/releases/tag/v0.4), [#115](https://github.com/Swordpdf/ps5-mvfg/issues/115), [#56](https://github.com/Swordpdf/ps5-mvfg/issues/56) |
| LPZ-Framegen, `lpz_framegen.elf` | v1.1.1 | Αναφέρθηκε λειτουργία σε FAT 13.60 με SDR, με τρεμόπαιγμα γύρω από τον χαρακτήρα. Άλλη δοκιμή στην ίδια έκδοση αναφέρει crash στο 67% της εσωτερικής ανάλυσης. [Release](https://github.com/Lilpez/LPZ-Framegen/releases/tag/v1.1.1), [#6](https://github.com/Lilpez/LPZ-Framegen/issues/6), [#2](https://github.com/Lilpez/LPZ-Framegen/issues/2) |
| VI-Patch, `vi-patch.elf` | v1.9.1 | Σε FAT 13.60 αναφέρθηκε κανονική φόρτωση save με **Custom Radio απενεργοποιημένο**. Η ίδια δοκιμή αναφέρει επαναλαμβανόμενο crash με ενεργό Custom Radio. [Release](https://github.com/ZiZc3/VI-Patch/releases/tag/v1.9.1), [#135](https://github.com/ZiZc3/VI-Patch/issues/135) |
| kstuff-ng, `kstuff.elf` | v1.00 beta | Το release δηλώνει υποστήριξη 13.60 και υπάρχει επιτυχής δοκιμή σε Slim. Η FAT Digital παραμένει ανεπιβεβαίωτη για αυτό το build. Υπάρχουν αναφορές crash με τις v1.01 και v1.02 σε 13.60. [Release](https://github.com/EchoStretch/kstuff-ng/releases/tag/v1.00), [#13](https://github.com/EchoStretch/kstuff-ng/issues/13), [#18](https://github.com/EchoStretch/kstuff-ng/issues/18) |
| Garlic SaveMgr, `garlic-savemgr.elf` | v2.0.2 | Προστέθηκε κατόπιν αιτήματος για χρήση από υπολογιστή στο τοπικό δίκτυο. Η λειτουργία σε FAT Digital 13.60 παραμένει ανεπιβεβαίωτη. Στη v2.0.2, η εντολή **Delete All Saves** για τίτλο σε USB μπορεί να διαγράψει τα saves του ίδιου τίτλου από την κονσόλα. [Release](https://github.com/earthonion/garlic-savemgr/releases/tag/v2.0.2), [#38](https://github.com/earthonion/garlic-savemgr/pull/38) |

Τα ELF ελέγχθηκαν ως προς τη μορφή και τα bytes. Η συμβατότητα βασίζεται στις παραπάνω upstream πηγές. Οι δοκιμές αφορούν τα μοντέλα, τις εκδόσεις του παιχνιδιού και τις ρυθμίσεις που περιγράφει κάθε αναφορά. Η κοινή παρουσία στον κατάλογο δεν πιστοποιεί ταυτόχρονη χρήση των mods. [Αναφορά σύγκρουσης LPZ και VI-Patch](https://github.com/ZiZc3/VI-Patch/issues/115)

## Ενημερώσεις

Το workflow **Update payload catalog** ελέγχει τα 30 πιο πρόσφατα releases κάθε upstream κάθε δύο ώρες στο λεπτό 17 (UTC). Για άμεσο έλεγχο, άνοιξε **Actions → Update payload catalog → Run workflow** στον κλάδο **main**. Τα νεότερα tags και η κατάσταση ελέγχου τους εμφανίζονται στο **Summary** κάθε run.

Για να εγκρίνεις νέα έκδοση, έλεγξε πρώτα την τεκμηρίωση συμβατότητας για 13.60 και τις αναφορές προβλημάτων. Στο [approvals.json](approvals.json), ενημέρωσε το `tag`, το `sha256` του συγκεκριμένου ELF και το `evidence` με σύνδεσμο προς τα upstream τεκμήρια. Το επόμενο run υπολογίζει το SHA-256 από το πραγματικό αρχείο, το συγκρίνει με το digest του GitHub και την έγκριση, επικυρώνει το JSON και δημοσιεύει την αλλαγή στο `main`.

Ένα καινούργιο release χρειάζεται έγκριση πριν μπει στον κατάλογο. Αν αποτύχει η λήψη, ο έλεγχος του ELF ή του checksum, η εκτέλεση αποτυγχάνει και διατηρείται ο προηγούμενος κατάλογος. Αλλαγή checksum στο ίδιο tag και υποβάθμιση έκδοσης απορρίπτονται.

## Τοπικοί έλεγχοι

Με Python 3.10+ και χωρίς πρόσθετες βιβλιοθήκες:

```sh
python3 -m unittest discover -s tests
python3 scripts/update_catalog.py --check
python3 scripts/update_catalog.py
```

Το `--check` εκτελείται εκτός δικτύου. Η τελευταία εντολή χρησιμοποιεί το GitHub API και ελέγχει τα ELF, χωρίς να τα εκτελεί. Προαιρετικά αναγνωρίζει τη μεταβλητή περιβάλλοντος `GH_TOKEN` για το API.
