# Lipu Viktoriin 

Lihtne ja lõbus Pythoni ning Tkinteri abil loodud graafiline viktoriinimäng, kus mängija peab pildi järgi ära tundma riikide lipud.
See programm aitab geograafiahuvilistel õppida riike ja nende lippe tundma. Valisime selle projekti, sest geograafia on meie jaoks huvitav ja see on hea viis oma teadmiste arendamiseks nii geograafias kui ka programmeerimises.

---

##  Kirjeldus
Mäng laseb kasutajal valida, kas ta soovib osaleda külalisena või nimega. Mängus saab riike filtreerida maailmajao järgi. Mäng valib juhuslikult riigi, laeb internetist vastava riigilipu pildi ja palub kasutajal sisestada riigi nime. Mäng arvestab punkte ja hoiab meeles parimat tulemust (rekordit), mille see ka salvestab tulemused.csv faili, kui kasutaja osaleb nimega.

---

### Mängureeglid:
* **Kuidas mängida:** Kirjuta terminalis: `python mang.py`, kui Pillow ja requests on üles laaditud ja kasutad python 3.x versiooni hakkab mäng tööle.
* **Õige vastus:** Saad 1 punkti ja liigud järgmise lipu juurde.
* **Vale vastus:** Sul on iga lipu ära arvamiseks **5 katset**.
* **Vihjed:**
  * Peale 2. valet vastust annab programm teada riigi pindala.
  * Peale 3. valet vastust annab programm teada riigi maailmajao (Ainult Kõik regioonid puhul).
  * Peale 4. valet vastust annab programm teada riigi pealinna.
* **Mängu lõpp / Nullimine:** Kui eksid 5 korda järjest ühe lipu puhul, nullitakse sinu praegune punktisumma ja näidatakse õiget vastust.

---

## Nõuded ja sõltuvused
Mängu mängimiseks on vaja internetiühendust.

Mängu käivitamiseks on vajalik **Python 3.x** ning järgmised teegid:
* `Pillow` (piltide töötlemiseks)
* `requests` (lippude allalaadimiseks veebist)

Samuti peab projektis olema fail `andmed.py`, mis sisaldab riikide andmeid (nimesid, koode, maailmajagu, pindala ja pealinna).

---

## Allikad:
* Lipupildid: https://flagcdn.com/  
* Pindala andmed: https://www.worldometers.info/et/geograafia/maailma-suurimad-riigid/ (andmed seisuga 14. detsember 2026)
