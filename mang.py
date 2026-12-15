import tkinter as tk
from random import randint
from io import BytesIO
import requests
from PIL import Image, ImageTk
# impordime kombineeritud riikide andmed, et kasutada nii regioone kui ka pindala, maailmajagu ja pealinna
from andmed import riikide_koodid

# --- globaalsed olekumuutujad (mängu hetkeseis) ---
kasutaja_nimi = ""  # hetkel mängiva kasutaja nimi
on_kylaline = False  # true, kui mängitakse külalisena (rekordeid ei salvestata)
tulemused = {}  # sõnastik mängijate parimatest tulemustest: {"nimi": punktid}
punktid = 0  # praeguse järjestikuse seeria punktid
punktide_max = 0  # aktiivse mängija seni parim tulemus
valed_katsed = 0  # mitmendat korda järjest on praeguse lipu puhul valesti vastatud
praegune_riik = None  # sõnastik riigist, mida parasjagu küsitakse
eelmine_riik = None  # viimati küsitud riik, et sama riik ei korduks kohe uuesti
lipu_foto = None  # hoitud viide pildile, et python/tkinter seda mälust ei kustutaks
praegune_lipu_pil = None  # originaalne pil-pilt, et lippu saaks akna suuruse järgi skaleerida
viimane_skaleeritud_suurus = None  # jätab meelde viimase lipupildi mõõdud
valitud_regioon = "Kõik regioonid"  # vasakust menüüst valitud regioonifilter
vastamine_lukus = False  # takistab topeltklikke ja kiirvastamist lühikese ooteaja jooksul

# =========================================================
# --- standardmuutujad (stiil, värvid, reeglid ja ajastused) ---
# =========================================================

# akna algmõõtmed pikslites, mille järgi arvutatakse skaleerimistegur
baas_laius = 850
baas_korgus = 620

# fondipered ja baassuurused erinevatele tekstielementidele
standard_font = "Segoe UI"
standard_tekst_suurus = 14
pealkiri_font_suurus = 18
alapealkiri_font_suurus = 18
regiooni_pealkiri_suurus = 15

# jooksev skaleeritud tekstisuurus (muutub akna suurendamisel)
praegune_tekst_suurus = standard_tekst_suurus

# standardvärvid (kuueteistkümnendkoodid ja tkinteri värvinimed)
taust_valge = "#c9cacc"
taust_hall = "#818181"
nupu_tavavarv = "#818181"
nupu_hover_varv = "#414141"
eraldusjoone_varv = "#555555"

tekst_must = "#000000"
tekst_tumehall = "#222222"
tekst_meeldetuletus = "#334155"
tekst_oige = "green"
tekst_vale = "red"
tekst_hoiatus = "#B45309"

# mängureeglid ja ajastused
maks_valesid_katseid = 5  # mitu valet vastust nullib jooksva seeria
viive_oige_ms = 500  # viide (ms) enne järgmist küsimust pärast õiget vastust
viive_vale_ms = 1500  # viide (ms) enne järgmist küsimust pärast 5. valet katset
lipu_allalaadimise_aeg = 5  # http-päringu maksimaalne ooteaeg sekundites
tulemuste_fail = "tulemused.csv"  # csv-fail mängijate parimate tulemuste hoidmiseks

# =========================================================
# =========================================================

# regioonide nimekiri vasakpoolse menüü jaoks
regioonid = [
    "Kõik regioonid",
    "Euroopa",
    "Aasia",
    "Aafrika",
    "Põhja-Ameerika",
    "Lõuna-Ameerika",
    "Austraalia ja Okeaania",
]

# =========================================================
# funktsioonid
# =========================================================


# --- fookuse ja kursori abifunktsioonid ---
def hoia_fookus_vastusel():
    """hoiab kursori sobivas sisestuskastis, et kasutaja saaks kohe kirjutada."""
    # kui mänguvaade on nähtaval ja vastamine pole ajutiselt lukus, suuname fookuse vastusekasti
    if mangu_raam.winfo_ismapped() and not vastamine_lukus:
        kasutaja_vastus.focus_set()

    # kui avatud on algvaade, hoiame kursori nime sisestamise kastis
    if nimi_raam.winfo_ismapped():
        nimi_sisestus.focus_set()


# --- tulemuste salvestamine ja edetabel ---
def lae_tulemused():
    """loeb csv-failist tulemused ja tagastab need sõnastikuna {nimi: max_tulemus}."""
    andmed = {}
    try:
        with open(tulemuste_fail, "r", encoding="utf-8") as fail:
            for rida in fail:
                rida = rida.strip()
                if not rida:
                    continue  # jätame tühjad read vahele

                osad = rida.split(",")
                if len(osad) != 2:
                    continue  # jätame vigase vorminguga read vahele

                # ühtlustame nime nii, et esimene täht on suur ("erik" -> "Erik")
                nimi = osad[0].strip().capitalize()
                tulemus_str = osad[1].strip()

                if nimi == "Nimi":
                    continue  # jätame päiserea vahele

                tulemus_arv = int(tulemus_str)
                # kui sama nimi esineb failis mitu korda, jätame alles suurima tulemuse
                andmed[nimi] = max(andmed.get(nimi, 0), tulemus_arv)
    except FileNotFoundError:
        # esimesel käivitamisel ei pruugi tulemuste faili veel olemas olla
        pass
    return andmed


def salvesta_tulemused():
    """kirjutab kõikide mängijate parimad tulemused csv-faili."""
    with open(tulemuste_fail, "w", encoding="utf-8") as fail:
        fail.write("nimi,max_tulemus\n")  # kirjutame esmalt veergude päise
        for nimi, max_tulemus in tulemused.items():
            fail.write(f"{nimi},{max_tulemus}\n")


def uuenda_edetabeli_kast():
    """uuendab vasakul all asuvat edetabeli kasti värskete tulemustega."""
    koik = lae_tulemused()

    # kui kasutaja mängib oma nimega (mitte külalisena), lisame ka tema hetke parima skoori
    if not on_kylaline and kasutaja_nimi:
        koik[kasutaja_nimi] = max(koik.get(kasutaja_nimi, 0), punktide_max)

    # eemaldame vanad sildid, et vältida ridade kordumist
    for vidin in tulemuste_sisu.winfo_children():
        vidin.destroy()

    # kui ühtegi tulemust pole, kuvame selge teate
    if not koik:
        tk.Label(
            tulemuste_sisu,
            text="Tulemusi veel pole",
            bg=taust_hall,
            fg=tekst_must,
            font=(standard_font, praegune_tekst_suurus),
        ).pack(anchor="w")
        return

    # sorteerime mängijad kahanevas järjekorras (suurim tulemus eespool)
    jarjestatud = sorted(koik.items(), key=lambda x: x[1], reverse=True)
    for koht, (nimi, skoor) in enumerate(jarjestatud, start=1):
        tk.Label(
            tulemuste_sisu,
            text=f"{koht}. {nimi} ({skoor})",
            bg=taust_hall,
            fg=tekst_must,
            font=(standard_font, praegune_tekst_suurus),
        ).pack(anchor="w", pady=2)


def uuenda_mangib_riba():
    """uuendab paremal üleval asuvat infokasti aktiivse mängija ja punktidega."""
    # kui aktiivset mängijat pole (nt algvaates), kuvame ainult pealkirja
    if not kasutaja_nimi:
        mangib_label.config(text="Mängib:")
        return

    mangija_kuva = "Külaline" if on_kylaline else kasutaja_nimi
    mangib_label.config(
        text=f"Mängib: {mangija_kuva}\nPunktid: {punktid}  |  Parim: {punktide_max}"
    )


def uuenda_rekordit():
    """värskendab parimat tulemust ja salvestab selle faili, kui mängija pole külaline."""
    global punktide_max

    # uuendame jooksva seansi parimat tulemust, kui praegune seeria on suurem
    if punktid > punktide_max:
        punktide_max = punktid

    uuenda_mangib_riba()

    # külalise skoori ei salvestata püsivalt csv-faili
    if not on_kylaline and kasutaja_nimi:
        if punktide_max > tulemused.get(kasutaja_nimi, 0):
            tulemused[kasutaja_nimi] = punktide_max
            salvesta_tulemused()

    uuenda_edetabeli_kast()


# --- regioonid ja kujundusabi ---
def uuenda_regioonide_stiili():
    """tõstab esile parajasti valitud regiooni ja ühtlustab ülejäänud nuppude ilme."""
    for r_nimi, lbl in regioon_sildid.items():
        if r_nimi == valitud_regioon:
            # aktiivne regioon eristub tumedama tausta ja paksendatud kirjaga
            lbl.config(
                bg=nupu_hover_varv,
                fg=tekst_must,
                font=(standard_font, praegune_tekst_suurus, "bold"),
            )
        else:
            # mitteaktiivne regioon jääb heledaks, kuid näitab, et tegu on klõpsatava valikuga
            lbl.config(
                bg=nupu_tavavarv,
                fg=tekst_tumehall,
                font=(standard_font, praegune_tekst_suurus, "normal"),
            )


def lisa_nupule_efekt(nupp):
    """lisab nupule käekursori ja värvimuutuse, kui hiir liigub nupu kohale."""
    nupp.config(
        bg=nupu_tavavarv,
        activebackground=nupu_hover_varv,
        relief="flat",
        cursor="hand2",
    )
    # hiire sisenemisel tumendame nuppu ja lahkumisel taastame tavavärvi
    nupp.bind("<Enter>", lambda e, w=nupp: w.config(bg=nupu_hover_varv))
    nupp.bind("<Leave>", lambda e, w=nupp: w.config(bg=nupu_tavavarv))


def vali_regioon(regioon):
    """muudab aktiivset regiooni ja laeb mängu ajal kohe uue lipu."""
    global valitud_regioon

    valitud_regioon = regioon
    uuenda_regioonide_stiili()

    # kui mäng käib ja vastamine pole lukus, liigume uue küsimuse juurde
    if mangu_raam.winfo_ismapped() and not vastamine_lukus:
        jargmine_kusimus()
    else:
        hoia_fookus_vastusel()


def saa_filtreeritud_riigid():
    """tagastab riikide nimekirja vastavalt hetkel valitud regioonile."""
    # kui valitud on "Kõik regioonid", tagastame kogu riikide loendi
    if not valitud_regioon or valitud_regioon == "Kõik regioonid":
        return riikide_koodid
    # filtreerime riigid välja 'continent' (või 'region') järgi; siin võrdleme 'continent' väärtusega
    return [r for r in riikide_koodid if r.get("continent") == valitud_regioon]


def vali_juhuslik_riik(riikide_valik):
    """valib antud nimekirjast juhusliku riigi, vältides võimalusel sama riiki järjest."""
    if len(riikide_valik) == 1:
        return riikide_valik[0]

    valik = riikide_valik[randint(0, len(riikide_valik) - 1)]

    # kordame valikut seni, kuni saame eri riigi (kui valikus on vähemalt kaks riiki)
    while eelmine_riik is not None and valik["code"] == eelmine_riik["code"]:
        valik = riikide_valik[randint(0, len(riikide_valik) - 1)]

    return valik


# --- lipupilt, skaleerimine ja tagasiside ---
def lae_lipu_pilt(riigi_kood):
    """laeb riigilipu pildi veebist ja salvestab originaalse pil-pildi."""
    try:
        url = f"https://flagcdn.com/w640/{riigi_kood}.png"
        vastus = requests.get(url, timeout=lipu_allalaadimise_aeg)
        vastus.raise_for_status()  # viskab vea, kui http-staatus pole korras (nt 404 või 500)

        # teisendame toorandmed mälupuhvri kaudu pil image objektiks
        return Image.open(BytesIO(vastus.content))
    except Exception:
        # kui internetiühendus või pildi laadimine ebaõnnestub, tagastame none
        return None


def arvuta_skaleerimistegur():
    """arvutab akna praeguse suuruse põhjal suumiteguri."""
    laius = aken.winfo_width()
    korgus = aken.winfo_height()

    # enne esmast renderdamist võib akna mõõt olla 1px; sel juhul kasutame tegurit 1.0
    if laius <= 1 or korgus <= 1:
        return 1.0

    skale = min(laius / baas_laius, korgus / baas_korgus)
    # piirame väärtuse, et tekst ei läheks liiga väikeseks ega hiiglaslikuks
    return max(0.85, min(skale, 1.8))


def uuenda_skaleerimist(event=None):
    """skaleerib fondid, vasaku veeru laiuse ja lipupildi vastavalt akna suurusele."""
    global praegune_tekst_suurus, viimane_skaleeritud_suurus, lipu_foto

    # reageerime ainult peaakna enda suuruse muutumisele, mitte alamvidinate sündmustele
    if event is not None and event.widget is not aken:
        return

    skale = arvuta_skaleerimistegur()

    # arvutame uued fondisuurused ja tagame neile minimaalsed piirid
    uus_tekst = max(10, round(standard_tekst_suurus * skale))
    uus_pealkiri = max(12, round(pealkiri_font_suurus * skale))
    uus_alapealkiri = max(12, round(alapealkiri_font_suurus * skale))
    uus_regioon_pealkiri = max(11, round(regiooni_pealkiri_suurus * skale))

    # uuendame fonte ja paigutust ainult siis, kui tekstisuurus on muutunud
    if uus_tekst != praegune_tekst_suurus:
        praegune_tekst_suurus = uus_tekst

        # kohandame ka vasaku veeru laiust, et suurem tekst mahuks mugavalt ära
        vasak_raam.config(width=int(235 * skale))

        # algvaate vidinad
        tervitus.config(font=(standard_font, uus_pealkiri, "bold"))
        nimi_kysitus.config(font=(standard_font, uus_tekst))
        nimi_sisestus.config(font=(standard_font, uus_alapealkiri))
        alusta_mangu_nupp.config(font=(standard_font, uus_tekst))
        voi_label.config(font=(standard_font, uus_alapealkiri))
        kylalise_nupp.config(font=(standard_font, uus_alapealkiri))
        nimi_teade.config(font=(standard_font, uus_tekst))

        # vasaku veeru pealkirjad ja nimekirjad
        regioonid_pealkiri_label.config(font=(standard_font, uus_regioon_pealkiri))
        tulemused_pealkiri_label.config(font=(standard_font, uus_tekst, "bold"))
        uuenda_regioonide_stiili()
        if mangu_raam.winfo_ismapped():
            uuenda_edetabeli_kast()

        # parema veeru mänguala vidinad
        mangib_label.config(font=(standard_font, uus_tekst))
        kusimus_label.config(font=(standard_font, uus_alapealkiri, "bold"))
        lipu_label.config(font=(standard_font, uus_tekst))
        kasutaja_vastus.config(font=(standard_font, uus_tekst))
        vastamine_nupp.config(font=(standard_font, uus_tekst))
        lopetamise_nupp.config(font=(standard_font, uus_tekst))
        tagasiside_label.config(
            font=(standard_font, uus_tekst),
            wraplength=max(300, int(420 * skale)),
        )

    # lipupildi suuruse kohandamine vastavalt akna suurusele (jätame ruumi alumistele vihjetele)
    if praegune_lipu_pil is not None:
        soovitud_laius = max(180, int(260 * skale))
        kuvasuhe = praegune_lipu_pil.height / praegune_lipu_pil.width
        soovitud_korgus = max(110, int(soovitud_laius * kuvasuhe))

        # skaleerime pil-pildi uuesti ainult siis, kui soovitud pikslimõõdud on muutunud
        if (soovitud_laius, soovitud_korgus) != viimane_skaleeritud_suurus:
            viimane_skaleeritud_suurus = (soovitud_laius, soovitud_korgus)
            skaleeritud_pilt = praegune_lipu_pil.resize(
                (soovitud_laius, soovitud_korgus), Image.Resampling.LANCZOS
            )
            lipu_foto = ImageTk.PhotoImage(skaleeritud_pilt)
            lipu_label.config(image=lipu_foto, text="")


def peida_tagasiside():
    """peidab alumise tagasisidekasti, kui parasjagu pole teadet vaja näidata."""
    tagasiside_label.config(text="")
    tagasiside_kast.pack_forget()


def naida_tagasisidet(tekst, varv):
    """kuvab alumises tagasisidekastis teate määratud värviga."""
    tagasiside_kast.config(padx=10, pady=6)
    tagasiside_label.config(text=tekst, fg=varv)
    # pakime kasti nähtavale ainult siis, kui see pole juba paigutatud
    if not tagasiside_kast.winfo_ismapped():
        tagasiside_kast.pack(fill="x", pady=(2, 0))


def maara_vastamise_lukk(lukus):
    """lukustab või vabastab sisestusvälja ja vasta-nupu üleminekuviite ajal."""
    global vastamine_lukus

    vastamine_lukus = lukus
    olek = "disabled" if lukus else "normal"
    vastamine_nupp.config(state=olek)
    # säilitame halli tausta ja musta kirja ka keelatud olekus
    kasutaja_vastus.config(
        state=olek,
        bg=taust_hall,
        fg=tekst_must,
        disabledbackground=taust_hall,
        disabledforeground=tekst_must,
    )

    if not lukus:
        hoia_fookus_vastusel()


# --- mänguloogika (küsimused ja vastamine) ---
def jargmine_kusimus(event=None):
    """valmistab ette ja kuvab uue lipuküsimuse."""
    global valed_katsed, praegune_riik, eelmine_riik
    global lipu_foto, praegune_lipu_pil, viimane_skaleeritud_suurus

    # lähtestame vooru oleku ja tühjendame eelmise vastuse ning tagasiside
    maara_vastamise_lukk(False)
    valed_katsed = 0
    kasutaja_vastus.delete(0, tk.END)
    peida_tagasiside()

    riikide_valik = saa_filtreeritud_riigid()
    praegune_riik = vali_juhuslik_riik(riikide_valik)
    eelmine_riik = praegune_riik

    uus_pil = lae_lipu_pilt(praegune_riik["code"])
    if uus_pil is not None:
        praegune_lipu_pil = uus_pil
        viimane_skaleeritud_suurus = None
        uuenda_skaleerimist()
    else:
        # varuteade juhuks, kui lipupildi laadimine ei õnnestu
        praegune_lipu_pil = None
        viimane_skaleeritud_suurus = None
        lipu_foto = None
        lipu_label.config(
            image="",
            text="Lippu ei õnnestunud laadida.\nKontrolli ühendust.",
        )

    # abistav logi konsooli arendamise või testimise jaoks
    print(f"Õige vastus: {praegune_riik['name']}")
    hoia_fookus_vastusel()


def kontrolli_vastust(event=None):
    """kontrollib kasutaja sisestatud riiginime ja haldab punkte ning katseid."""
    global punktid, valed_katsed

    # eirame sisendit, kui vastamine on üleminekuviite ajal lukus või riiki pole valitud
    if vastamine_lukus or praegune_riik is None:
        return

    sisestus = kasutaja_vastus.get().strip()

    # tühi sisestus annab lihtsalt vihje ega kuluta katset
    if not sisestus:
        naida_tagasisidet("Kirjuta riigi nimi enne vastamist.", tekst_meeldetuletus)
        hoia_fookus_vastusel()
        return

    oige = praegune_riik["name"]

    # võrdleme tõstutundetult, et nt "eesti" ja "Eesti" oleksid mõlemad õiged
    if sisestus.lower() == oige.lower():
        punktid += 1
        uuenda_rekordit()
        naida_tagasisidet("Õige! Tubli!", tekst_oige)
        kasutaja_vastus.delete(0, tk.END)
        # lukustame vastamise lühikese viite ajaks, et vältida topeltklõpse enne uut lippu
        maara_vastamise_lukk(True)
        aken.after(viive_oige_ms, jargmine_kusimus)
    else:
        valed_katsed += 1
        if valed_katsed >= maks_valesid_katseid:
            # pärast lubatud arvu valesid katseid nullime seeria ja näitame õiget riiki
            punktid = 0
            uuenda_mangib_riba()
            naida_tagasisidet(
                f"{maks_valesid_katseid} valet katset! Õige oli: {oige}",
                tekst_vale,
            )
            kasutaja_vastus.delete(0, tk.END)
            maara_vastamise_lukk(True)
            aken.after(viive_vale_ms, jargmine_kusimus)
        else:
            # teavitame mängijat allesjäänud katsetest ja anname vajadusel järkjärgulisi vihjeid
            jaanud = maks_valesid_katseid - valed_katsed
            vihjed = ""

            # 2. vale katse järel lisame vihjeks riigi pindala
            if valed_katsed >= 2:
                vihjed += f"\nRiigi pindala on {praegune_riik['area_km2']} km2."
            # 3. vale katse järel lisame vihjeks maailmajao
            if valed_katsed >= 3 and valitud_regioon == "Kõik regioonid":
                vihjed += f"\nRiik asetseb {praegune_riik['continent']} maailmajaos."
            # 4. vale katse järel lisame vihjeks pealinna
            if valed_katsed >= 4:
                vihjed += f"\nRiigi pealinn on {praegune_riik['capital']}."

            naida_tagasisidet(
                f"Vale vastus! Katseid jäänud: {jaanud}{vihjed}",
                tekst_hoiatus,
            )
            kasutaja_vastus.delete(0, tk.END)
            hoia_fookus_vastusel()


# --- vaadete vahetamine (algvaade <-> mäng) ---
def ava_manguvaade():
    """värskendab mänguekraani andmed ja peidab nime sisestamise vaate."""
    uuenda_mangib_riba()
    uuenda_edetabeli_kast()
    uuenda_regioonide_stiili()

    nimi_raam.pack_forget()
    mangu_raam.pack(fill="both", expand=True)
    jargmine_kusimus()


def alusta_mangu(event=None):
    """käivitab mängu sisestatud mängijanimega ja laeb varasemad tulemused."""
    global kasutaja_nimi, on_kylaline, punktid, punktide_max, tulemused

    nimi = nimi_sisestus.get().strip().capitalize()
    if not nimi:
        nimi_teade.config(text="Palun kirjuta oma nimi!", fg=tekst_vale)
        hoia_fookus_vastusel()
        return

    on_kylaline = False
    kasutaja_nimi = nimi
    tulemused = lae_tulemused()
    punktid = 0
    punktide_max = tulemused.get(kasutaja_nimi, 0)

    nimi_teade.config(text="")
    ava_manguvaade()


def mangi_kylalisena():
    """käivitab mängu külalisrežiimis nii, et tulemusi ei salvestata faili."""
    global kasutaja_nimi, on_kylaline, punktid, punktide_max

    on_kylaline = True
    kasutaja_nimi = "Külaline"
    punktid = 0
    punktide_max = 0

    nimi_teade.config(text="")
    ava_manguvaade()


def lopeta_mang():
    """lõpetab aktiivse seeria, salvestab vajadusel rekordi ja naaseb algvaatesse."""
    global punktid, valed_katsed, kasutaja_nimi, on_kylaline, eelmine_riik

    uuenda_rekordit()
    maara_vastamise_lukk(False)

    # lähtestame mängu ajutised olekumuutujad
    punktid = 0
    valed_katsed = 0
    kasutaja_nimi = ""
    on_kylaline = False
    eelmine_riik = None
    peida_tagasiside()

    mangu_raam.pack_forget()
    nimi_raam.pack(fill="both", expand=True)

    nimi_sisestus.delete(0, tk.END)
    hoia_fookus_vastusel()


# =========================================================
# =========================================================


# =========================================================
# --- kasutajaliides (tkinteri vaated) ---
# =========================================================
# loome peaakna ja määrame selle pealkirja, algsuuruse ning taustavärvi
aken = tk.Tk()
aken.title("Lipu viktoriin")
aken.geometry(f"{baas_laius}x{baas_korgus}")
aken.configure(bg=taust_valge)

# --- 1. vaade: nime küsimine ja külalisrežiim ---
nimi_raam = tk.Frame(aken, bg=taust_valge)
nimi_raam.pack(fill="both", expand=True)

tervitus = tk.Label(
    nimi_raam,
    text="Tere tulemast lipu viktoriini!",
    bg=taust_valge,
    fg=tekst_must,
    font=(standard_font, pealkiri_font_suurus, "bold"),
)
tervitus.pack(pady=(110, 15))

nimi_kysitus = tk.Label(
    nimi_raam,
    text="Sisesta oma nimi:",
    bg=taust_valge,
    fg=tekst_must,
    font=(standard_font, standard_tekst_suurus),
)
nimi_kysitus.pack(pady=5)

nimi_sisestus = tk.Entry(
    nimi_raam,
    bg=taust_hall,
    fg=tekst_must,
    relief="flat",
    font=(standard_font, standard_tekst_suurus),
    justify="center",
    width=30,
)
nimi_sisestus.pack(pady=10)
nimi_sisestus.focus_set()  # kursor kohe nimevälja
nimi_sisestus.bind("<Return>", alusta_mangu)  # enter alustab mängu
# lühike viide (10 ms) hoiab fookust õiges kastis ka siis, kui fookus ajutiselt kaob
nimi_sisestus.bind("<FocusOut>", lambda e: aken.after(10, hoia_fookus_vastusel))

alusta_mangu_nupp = tk.Button(
    nimi_raam,
    text="Alusta mängu",
    command=alusta_mangu,
    font=(standard_font, standard_tekst_suurus),
    width=16,
)
alusta_mangu_nupp.pack(pady=8)
lisa_nupule_efekt(alusta_mangu_nupp)

voi_label = tk.Label(
    nimi_raam,
    text="Või",
    bg=taust_valge,
    fg=tekst_must,
    font=(standard_font, alapealkiri_font_suurus),
)
voi_label.pack(pady=4)

kylalise_nupp = tk.Button(
    nimi_raam,
    text="Mängi külalisena",
    command=mangi_kylalisena,
    font=(standard_font, alapealkiri_font_suurus),
    width=16,
)
kylalise_nupp.pack(pady=8)
lisa_nupule_efekt(kylalise_nupp)

nimi_teade = tk.Label(
    nimi_raam,
    text="",
    bg=taust_valge,
    font=(standard_font, standard_tekst_suurus),
)
nimi_teade.pack(pady=6)

# --- 2. vaade: põhimäng ---
mangu_raam = tk.Frame(aken, bg=taust_valge)

# vasak veerg: regioonide valik üleval ja edetabel all
vasak_raam = tk.Frame(mangu_raam, bg=taust_valge, width=235)
vasak_raam.pack(side=tk.LEFT, fill="y", padx=(25, 14), pady=20)
vasak_raam.pack_propagate(False)  # takistab vasaku veeru laiuse kokkutõmbumist sisu järgi

regioonid_pealkiri_label = tk.Label(
    vasak_raam,
    text="Regioonid",
    bg=taust_valge,
    fg=tekst_must,
    font=(standard_font, regiooni_pealkiri_suurus),
)
regioonid_pealkiri_label.pack(anchor="w")

# peen horisontaalne eraldusjoon pealkirja all
tk.Frame(vasak_raam, bg=eraldusjoone_varv, height=1).pack(fill="x", pady=(4, 10))

# loome regioonide nupud/sildid koos hiireefektidega
regioon_sildid = {}
for reg in regioonid:
    lbl = tk.Label(
        vasak_raam,
        text=reg,
        bg=nupu_tavavarv,
        fg=tekst_tumehall,
        font=(
            standard_font,
            standard_tekst_suurus,
            "bold" if reg == valitud_regioon else "normal",
        ),
        anchor="w",
        padx=10,
        pady=5,
        cursor="hand2",
    )
    lbl.pack(fill="x", pady=3)
    # sidume klõpsu ja hiireliikumise sündmused regiooni valimise ning stiili värskendamisega
    lbl.bind("<Button-1>", lambda e, r=reg: vali_regioon(r))
    lbl.bind("<Enter>", lambda e, w=lbl: w.config(bg=nupu_hover_varv))
    lbl.bind("<Leave>", lambda e, r=reg: uuenda_regioonide_stiili())
    regioon_sildid[reg] = lbl

uuenda_regioonide_stiili()

# alumine edetabeli kast vasakus veerus
tulemuste_kast = tk.Frame(vasak_raam, bg=taust_hall, padx=12, pady=10)
tulemuste_kast.pack(side=tk.BOTTOM, fill="x")

# horisontaalne eraldusjoon regioonide ja tulemuste kasti vahel
tk.Frame(vasak_raam, bg=eraldusjoone_varv, height=2).pack(
    side=tk.BOTTOM, fill="x", pady=(12, 12)
)

tulemused_pealkiri_label = tk.Label(
    tulemuste_kast,
    text="Tulemused:",
    bg=taust_hall,
    fg=tekst_must,
    font=(standard_font, standard_tekst_suurus, "bold"),
)
tulemused_pealkiri_label.pack(anchor="w", pady=(0, 6))

# sisemine raam, mille sisse lisatakse dünaamiliselt edetabeli read
tulemuste_sisu = tk.Frame(tulemuste_kast, bg=taust_hall)
tulemuste_sisu.pack(fill="x")

# vertikaalne eraldusjoon vasaku veeru (regioonid + tulemused) ja parema mänguala vahel
tk.Frame(mangu_raam, bg=eraldusjoone_varv, width=2).pack(
    side=tk.LEFT, fill="y", pady=20
)

# parem veerg: mängijainfo, küsimus, lipp, sisestuskast, nupud ja tagasiside
parem_raam = tk.Frame(mangu_raam, bg=taust_valge)
parem_raam.pack(side=tk.LEFT, fill="both", expand=True, padx=(16, 30), pady=12)

# ülemine riba aktiivse mängija ja punktide kuvamiseks
mangib_riba = tk.Frame(parem_raam, bg=taust_hall, pady=6)
mangib_riba.pack(fill="x", pady=(0, 6))

mangib_label = tk.Label(
    mangib_riba,
    text="Mängib:",
    bg=taust_hall,
    fg=tekst_must,
    font=(standard_font, standard_tekst_suurus),
    justify="center",
)
mangib_label.pack(expand=True, anchor="center")

# küsimuse pealkiri
kusimus_label = tk.Label(
    parem_raam,
    text="Mis riigi lipp see on?",
    bg=taust_valge,
    fg=tekst_must,
    font=(standard_font, alapealkiri_font_suurus, "bold"),
)
kusimus_label.pack(pady=(0, 4))

# lipu kuvamisala musta raamiga
lipu_label = tk.Label(
    parem_raam,
    text="",
    bg=taust_valge,
    fg=tekst_must,
    relief="solid",
    bd=2,
    font=(standard_font, standard_tekst_suurus),
)
lipu_label.pack(pady=(0, 8))

# vastuse sisestusväli
kasutaja_vastus = tk.Entry(
    parem_raam,
    bg=taust_hall,
    fg=tekst_must,
    relief="flat",
    font=(standard_font, standard_tekst_suurus),
    justify="center",
    width=30,
)
kasutaja_vastus.pack(pady=(0, 8), ipady=4)
kasutaja_vastus.bind("<Return>", kontrolli_vastust)  # enter kinnitab vastuse
kasutaja_vastus.bind("<FocusOut>", lambda e: aken.after(10, hoia_fookus_vastusel))

# nuppude rida: "vasta" ja "lõpeta"
nupud_rida = tk.Frame(parem_raam, bg=taust_valge)
nupud_rida.pack(pady=(0, 8))

vastamine_nupp = tk.Button(
    nupud_rida,
    text="Vasta",
    command=kontrolli_vastust,
    font=(standard_font, standard_tekst_suurus),
    width=12,
    pady=6,
)
vastamine_nupp.pack(side=tk.LEFT, padx=(0, 24))
lisa_nupule_efekt(vastamine_nupp)

lopetamise_nupp = tk.Button(
    nupud_rida,
    text="Lõpeta",
    command=lopeta_mang,
    font=(standard_font, standard_tekst_suurus),
    width=12,
    pady=6,
)
lopetamise_nupp.pack(side=tk.LEFT)
lisa_nupule_efekt(lopetamise_nupp)

# alumine tagasisidekast (kuvatakse vajadusel õige või vale vastuse järel)
tagasiside_kast = tk.Frame(parem_raam, bg=taust_hall, padx=10, pady=6)

tagasiside_label = tk.Label(
    tagasiside_kast,
    text="",
    bg=taust_hall,
    font=(standard_font, standard_tekst_suurus),
    wraplength=420,
    justify="center",
)
tagasiside_label.pack(expand=True, anchor="center")

# seome akna suuruse muutmise skaleerimisfunktsiooniga
aken.bind("<Configure>", uuenda_skaleerimist)

# käivitame tkinteri sündmuste tsükli
aken.mainloop()
