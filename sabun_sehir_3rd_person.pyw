from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import math
import random
import textwrap
import threading

try:
    import winsound
except ImportError:
    winsound = None

# =====================================================
#  AYARLAR
# =====================================================
DUNYA = 120            # şehir 120x120 birim (-60 ile +60 arası)
HILE_GEREKEN = 5       # hile paneli için gereken görev sayısı (test için 1 yapabilirsin)

# =====================================================
#  OYUN DURUMU
# =====================================================
sabun_sayisi = 0
tamamlanan = 0
t = 0.0

harita_acik = False
hile_acik = False
imlec_modu = False
hile_buf = ""

yakin_gorev = None
yakin_npc = None
dialog_npc = None
dialog_i = 0
toast_id = 0
son_ipucu = ""

# =====================================================
#  GÖREVLER (yeni görev eklemek için buraya sözlük ekle)
# =====================================================
gorevler = [
    {
        "ad": "İlk Sabun",
        "aciklama": "Şehrin doğusunda parlayan sarı ışığı takip et. "
                    "Sabunun yanına gidip E tuşuna bas.",
        "poz": (34, 8),
        "odul": 1,
        "tamam": False,
        "obj": None,
        "nesneler": [],
    },
]

# =====================================================
#  ŞEHİR VERİLERİ
# =====================================================
def B(x, z, w, d, h, renk):
    return {"x": x, "z": z, "w": w, "d": d, "h": h, "renk": renk}

BINALAR = [
    B(-25, -25, 12, 12, 14, "#8d99ae"),
    B(-25, 25, 14, 10, 20, "#b08968"),
    B(25, -25, 10, 14, 10, "#6c757d"),
    B(25, 25, 12, 12, 25, "#7d8597"),
    B(-45, -12, 10, 10, 8, "#a68a64"),
    B(45, 15, 10, 12, 16, "#9d8189"),
    B(-12, -45, 14, 10, 12, "#6b9080"),
    B(15, 45, 12, 10, 18, "#bc6c25"),
    B(-45, 40, 10, 10, 12, "#8d99ae"),
    B(45, -45, 12, 12, 9, "#b08968"),
    B(-12, 15, 6, 6, 6, "#a68a64"),
    B(12, -14, 6, 8, 7, "#6c757d"),
]

NPCLER = [
    {
        "ad": "Sabun Ayhan", "x": 4, "z": -8, "renk": color.azure,
        "satirlar": [
            "Selam yabancı! Ben Sabun Ayhan, bu şehrin sabun ustasıyım.",
            "Şehrin doğusunda parlayan bir sabun var. Senin ilk sabunun o!",
            "Sarı ışığı takip et ve E tuşuyla al. Minimap'te de yeşil nokta olarak görünür.",
        ],
    },
    {
        "ad": "Ömil Purna Yıldızı", "x": -8, "z": 8, "renk": color.magenta,
        "satirlar": [
            "Ben Ömil Purna Yıldızı! Şehrin en meşhur sabun koleksiyoncusuyum.",
            "P tuşuna basarsan büyük haritayı ve görevlerini görürsün.",
            "Beş görev bitirirsen sol üstteki kırmızı panelin kilidi açılır, bu bir sır!",
        ],
    },
    {
        "ad": "Bekçi Mehmet", "x": -35, "z": 0, "renk": color.orange,
        "satirlar": [
            "Şehir güvenli ama sınır duvarlarından atlamaya çalışma.",
            "Yeni görevler yakında gelecek, gözünü açık tut.",
        ],
    },
    {
        "ad": "Küçük Elif", "x": 25, "z": -3, "renk": color.lime,
        "satirlar": [
            "Sabunlar çok güzel kokuyor değil mi?",
            "Doğuya doğru git, orada parlak bir şey gördüm!",
        ],
    },
]

# =====================================================
#  SES
# =====================================================
def ses(frekans, sure):
    if winsound is None:
        return
    threading.Thread(target=winsound.Beep, args=(frekans, sure), daemon=True).start()

# =====================================================
#  UYGULAMA VE DÜNYA
# =====================================================
app = Ursina(title="Sabun Oyunu 3D", borderless=False)
camera.fov = 90
Sky()

# Zemin
Entity(model="plane", scale=(DUNYA, 1, DUNYA), texture="grass",
       texture_scale=(DUNYA // 4, DUNYA // 4), color=color.hex("#7fb77f"),
       collider="mesh")

# Yollar
Entity(model="plane", scale=(DUNYA, 1, 8), y=0.03, color=color.hex("#3a3a44"))
Entity(model="plane", scale=(8, 1, DUNYA), y=0.03, color=color.hex("#3a3a44"))

# Sınır duvarları
for wx, wz, sx, sz in [(0, DUNYA / 2, DUNYA, 1), (0, -DUNYA / 2, DUNYA, 1),
                       (DUNYA / 2, 0, 1, DUNYA), (-DUNYA / 2, 0, 1, DUNYA)]:
    Entity(model="cube", color=color.hex("#555566"), scale=(sx, 8, sz),
           position=(wx, 4, wz), collider="box")

# Binalar
for b in BINALAR:
    Entity(model="cube", texture="white_cube", color=color.hex(b["renk"]),
           texture_scale=(b["w"] / 3, b["h"] / 3),
           scale=(b["w"], b["h"], b["d"]),
           position=(b["x"], b["h"] / 2, b["z"]), collider="box")
    Entity(model="cube", color=color.hex("#2b2d42"),
           scale=(b["w"] + 0.6, 0.4, b["d"] + 0.6),
           position=(b["x"], b["h"] + 0.2, b["z"]))

def bina_icinde(x, z, pay=3):
    for b in BINALAR:
        if abs(x - b["x"]) < b["w"] / 2 + pay and abs(z - b["z"]) < b["d"] / 2 + pay:
            return True
    return False

# Ağaçlar
random.seed(7)
agac = 0
while agac < 30:
    ax = random.uniform(-55, 55)
    az = random.uniform(-55, 55)
    if abs(ax) < 7 or abs(az) < 7 or bina_icinde(ax, az):
        continue
    if any(math.hypot(ax - g["poz"][0], az - g["poz"][1]) < 6 for g in gorevler):
        continue
    if any(math.hypot(ax - n["x"], az - n["z"]) < 4 for n in NPCLER):
        continue
    Entity(model="cube", color=color.brown, scale=(0.7, 3, 0.7),
           position=(ax, 1.5, az), collider="box")
    Entity(model="sphere", color=color.hex("#2d6a4f"), scale=3.5,
           position=(ax, 4.2, az))
    agac += 1

# NPC'ler
for n in NPCLER:
    e = Entity(position=(n["x"], 0, n["z"]))
    Entity(parent=e, model="cube", color=n["renk"], scale=(1, 1.5, 0.6),
           y=0.75, collider="box")
    Entity(parent=e, model="sphere", color=color.hex("#f1c27d"), scale=0.7, y=1.9)
    n["entity"] = e

# Görev nesneleri (parlayan sabun + ışık sütunu)
def gorev_nesnesi_olustur(g):
    gx, gz = g["poz"]
    sabun_obj = Entity(model="cube", color=color.hex("#ff9ecb"),
                       scale=(0.8, 0.4, 0.5), position=(gx, 1.0, gz))
    isik = Entity(model="cube", color=color.yellow, scale=(0.25, 30, 0.25),
                  position=(gx, 15, gz))
    isik.alpha = 0.4
    g["obj"] = sabun_obj
    g["nesneler"] = [sabun_obj, isik]

for g in gorevler:
    gorev_nesnesi_olustur(g)

# Oyuncu
player = FirstPersonController(position=(0, 2, -12))
player.speed = 10

# =====================================================
#  HARİTA GÖRÜNÜMÜ (minimap ve büyük harita aynı sınıf)
# =====================================================
class HaritaGorunum(Entity):
    def __init__(self, boyut, merkez, nokta):
        super().__init__(parent=camera.ui, position=(merkez[0], merkez[1], 0))
        k = boyut / DUNYA
        self.k = k
        Entity(parent=self, model="quad", color=color.white,
               scale=(boyut + 0.012, boyut + 0.012), z=0.03)
        Entity(parent=self, model="quad", color=color.hex("#2e4a2e"),
               scale=(boyut, boyut), z=0.02)
        Entity(parent=self, model="quad", color=color.hex("#555566"),
               scale=(boyut, 8 * k), z=0.01)
        Entity(parent=self, model="quad", color=color.hex("#555566"),
               scale=(8 * k, boyut), z=0.01)
        for b in BINALAR:
            Entity(parent=self, model="quad", color=color.hex("#b0b0b8"),
                   scale=(b["w"] * k, b["d"] * k),
                   position=(b["x"] * k, b["z"] * k, 0))
        for n in NPCLER:
            Entity(parent=self, model="quad", color=color.azure, scale=nokta,
                   position=(n["x"] * k, n["z"] * k, -0.01))
        self.gorev_noktalari = []
        for g in gorevler:
            d = Entity(parent=self, model="quad", color=color.lime, scale=nokta * 1.3,
                       position=(g["poz"][0] * k, g["poz"][1] * k, -0.01))
            self.gorev_noktalari.append(d)
        self.oyuncu = Entity(parent=self, model="quad", color=color.yellow,
                             scale=nokta * 1.2, z=-0.03)
        self.yon = Entity(parent=self, model="quad", color=color.orange,
                          scale=nokta * 0.7, z=-0.03)
        self.nokta = nokta

    def guncelle(self):
        k = self.k
        px, pz = player.x * k, player.z * k
        self.oyuncu.position = (px, pz, -0.03)
        r = math.radians(player.rotation_y)
        self.yon.position = (px + math.sin(r) * self.nokta * 1.3,
                             pz + math.cos(r) * self.nokta * 1.3, -0.04)
        for g, d in zip(gorevler, self.gorev_noktalari):
            d.enabled = not g["tamam"]

aspect = window.aspect_ratio
mini = HaritaGorunum(0.3, (-0.5 * aspect + 0.18, -0.5 + 0.18), 0.014)

harita_buyuk = HaritaGorunum(0.8, (-0.3, 0), 0.022)
harita_buyuk.enabled = False

# Görev paneli (P tuşu)
gorev_panel = Entity(parent=camera.ui, enabled=False)
Entity(parent=gorev_panel, model="quad", color=color.hex("#313244"),
       scale=(0.56, 0.8), position=(0.45, 0, 0.02))
Text(parent=gorev_panel, text="GÖREVLER", origin=(-0.5, 0.5),
     position=(0.2, 0.36, -0.01), scale=1.5, color=color.yellow)
gorev_liste = Text(parent=gorev_panel, text="", origin=(-0.5, 0.5),
                   position=(0.2, 0.28, -0.01), scale=0.9)
Text(parent=gorev_panel, text="Sarı: sen   Mavi: NPC   Yeşil: görev",
     origin=(-0.5, 0), position=(0.2, -0.36, -0.01), scale=0.75)

# =====================================================
#  HUD
# =====================================================
sabun_text = Text(text="", origin=(0, 0), position=(0, 0.46), scale=1.8, color=color.lime)
gorev_sayac = Text(text="", origin=(0, 0), position=(0, 0.41), scale=1.0, color=color.white)
takip = Text(text="", origin=(0.5, 0.5), position=(0.5 * aspect - 0.02, 0.48),
             scale=0.9, color=color.yellow)
Text(text="P: Harita/Görevler   E: Etkileşim   TAB: İmleç", origin=(0.5, -0.5),
     position=(0.5 * aspect - 0.02, -0.48), scale=0.75, color=color.light_gray)

ipucu = Text(text="", origin=(0, 0), position=(0, -0.15), scale=1.4,
             color=color.white, enabled=False)

toast = Text(text="", origin=(0, 0), position=(0, 0.32), scale=1.6,
             color=color.lime, enabled=False)

# Diyalog kutusu
dialog_ui = Entity(parent=camera.ui, enabled=False)
Entity(parent=dialog_ui, model="quad", color=color.hex("#1e1e2e"),
       scale=(0.95, 0.22), position=(0, -0.33, 0.02))
dialog_ad = Text(parent=dialog_ui, text="", origin=(-0.5, 0), position=(-0.44, -0.25, -0.01),
                 scale=1.3, color=color.yellow)
dialog_satir = Text(parent=dialog_ui, text="", origin=(-0.5, 0.5),
                    position=(-0.44, -0.285, -0.01), scale=1.0, color=color.white)
Text(parent=dialog_ui, text="E: Devam", origin=(0.5, 0), position=(0.44, -0.42, -0.01),
     scale=0.8, color=color.light_gray)

# Hile paneli
hile_panel = Entity(parent=camera.ui, enabled=False)
Entity(parent=hile_panel, model="quad", color=color.hex("#313244"),
       scale=(0.6, 0.36), z=0.02)
Entity(parent=hile_panel, model="quad", color=color.hex("#1e1e2e"),
       scale=(0.5, 0.07), position=(0, 0, 0.01))
Text(parent=hile_panel, text="Hile Kodu Gir", origin=(0, 0),
     position=(0, 0.12, -0.01), scale=1.4)
hile_yazi = Text(parent=hile_panel, text="_", origin=(0, 0),
                 position=(0, 0, -0.02), scale=1.4, color=color.lime)
Text(parent=hile_panel, text="Enter: Onayla", origin=(0, 0),
     position=(0, -0.1, -0.01), scale=0.9, color=color.light_gray)

# =====================================================
#  FONKSİYONLAR
# =====================================================
def mesaj_goster(metin, renk=color.lime, sure=2.5):
    global toast_id
    toast_id += 1
    benim = toast_id
    toast.text = metin
    toast.color = renk
    toast.enabled = True

    def sil():
        if toast_id == benim:
            toast.enabled = False

    invoke(sil, delay=sure)

def hud_guncelle():
    sabun_text.text = f"Sabun: {sabun_sayisi}"
    gorev_sayac.text = f"Tamamlanan görev: {tamamlanan}/{HILE_GEREKEN}"
    aktif = [g for g in gorevler if not g["tamam"]]
    takip.text = f"Görev: {aktif[0]['ad']}" if aktif else "Tüm görevler tamam!"
    hile_buton.text = "Hile Paneli" if tamamlanan >= HILE_GEREKEN else "Hile Paneli (Kilitli)"

def gorev_listesi_yaz():
    satirlar = []
    for g in gorevler:
        isaret = "[X]" if g["tamam"] else "[ ]"
        satirlar.append(f"{isaret} {g['ad']}")
        satirlar.append(textwrap.fill(g["aciklama"], 40,
                                      initial_indent="      ", subsequent_indent="      "))
        satirlar.append(f"      Ödül: +{g['odul']} sabun")
        satirlar.append("")
    satirlar.append(f"Tamamlanan: {tamamlanan}/{HILE_GEREKEN}")
    satirlar.append("(Hile Paneli için gerekli)")
    gorev_liste.text = "\n".join(satirlar)

def durum_guncelle():
    serbest = harita_acik or hile_acik or imlec_modu
    player.enabled = not serbest
    mouse.locked = not serbest
    mouse.visible = serbest
    harita_buyuk.enabled = harita_acik
    gorev_panel.enabled = harita_acik
    if harita_acik:
        gorev_listesi_yaz()
        harita_buyuk.guncelle()

def hile_yazi_guncelle():
    hile_yazi.text = hile_buf + "_"

def hile_buton_tikla():
    global hile_acik, hile_buf
    if tamamlanan < HILE_GEREKEN:
        mesaj_goster(f"Açmak için en az {HILE_GEREKEN} görev tamamla "
                     f"({tamamlanan}/{HILE_GEREKEN})", color.red)
        ses(300, 200)
        return
    hile_acik = True
    hile_buf = ""
    hile_yazi_guncelle()
    hile_panel.enabled = True
    durum_guncelle()

def hile_kapat():
    global hile_acik
    hile_acik = False
    hile_panel.enabled = False
    durum_guncelle()

def hile_onayla():
    global sabun_sayisi, hile_buf
    kod = hile_buf.strip().upper()
    if kod == "SABUNX2":
        sabun_sayisi *= 2
    elif kod.startswith("SETSABUN") and kod[8:].isdigit() and len(kod[8:]) <= 9:
        sabun_sayisi = int(kod[8:])
    else:
        mesaj_goster("Geçersiz kod!", color.red)
        ses(300, 200)
        hile_buf = ""
        hile_yazi_guncelle()
        return
    hud_guncelle()
    hile_kapat()
    mesaj_goster("HİLE ETKİNLEŞTİ", color.lime)
    ses(1500, 200)

def gorev_tamamla(g):
    global sabun_sayisi, tamamlanan
    g["tamam"] = True
    tamamlanan += 1
    sabun_sayisi += g["odul"]
    for n in g["nesneler"]:
        destroy(n)
    g["obj"] = None
    g["nesneler"] = []
    hud_guncelle()
    mesaj_goster(f"GÖREV TAMAMLANDI: {g['ad']}  (+{g['odul']} sabun)", color.lime)
    ses(900, 100)
    invoke(ses, 1300, 200, delay=0.15)
    if tamamlanan == HILE_GEREKEN:
        invoke(mesaj_goster, "Hile Paneli açıldı!", color.red, delay=2.7)

def dialog_goster():
    dialog_ad.text = dialog_npc["ad"]
    dialog_satir.text = textwrap.fill(dialog_npc["satirlar"][dialog_i], 58)
    dialog_ui.enabled = True

def dialog_kapat():
    global dialog_npc, dialog_i
    dialog_npc = None
    dialog_i = 0
    dialog_ui.enabled = False

def etkilesim():
    global dialog_npc, dialog_i
    if dialog_npc is not None:
        dialog_i += 1
        if dialog_i >= len(dialog_npc["satirlar"]):
            dialog_kapat()
        else:
            dialog_goster()
            ses(700, 40)
        return
    if yakin_gorev is not None:
        gorev_tamamla(yakin_gorev)
        return
    if yakin_npc is not None:
        dialog_npc = yakin_npc
        dialog_i = 0
        dialog_goster()
        ses(700, 40)

# =====================================================
#  BUTONLAR
# =====================================================
Button(parent=hile_panel, text="X", color=color.red, scale=(0.05, 0.05),
       position=(0.265, 0.14, -0.02), on_click=hile_kapat)

hile_buton = Button(text=" ", color=color.red,
                    scale=(0, 0),
                    position=(-99 * aspect + 99, 99),
                    on_click=hile_buton_tikla)

hud_guncelle()

# =====================================================
#  GİRDİ VE GÜNCELLEME
# =====================================================
def input(key):
    global harita_acik, imlec_modu, hile_buf

    # Hile paneli açıkken klavye yazı yazmak içindir
    if hile_acik:
        if key == "enter":
            hile_onayla()
            return
        elif key == "backspace":
            hile_buf = hile_buf[:-1]
        elif len(key) == 1 and key.isalnum() and len(hile_buf) < 20:
            hile_buf += key
        hile_yazi_guncelle()
        return

    if key == "p":
        harita_acik = not harita_acik
        durum_guncelle()
        return
    if harita_acik:
        return

    if key == "tab":
        imlec_modu = not imlec_modu
        durum_guncelle()
    elif key == "h":
        hile_buton_tikla()
    elif key == "e":
        etkilesim()

def update():
    global t, yakin_gorev, yakin_npc, son_ipucu
    t += time.dt

    # Sabun animasyonu ve yakınlık kontrolü
    yakin_gorev = None
    for g in gorevler:
        if g["tamam"] or g["obj"] is None:
            continue
        g["obj"].rotation_y += 90 * time.dt
        g["obj"].y = 1.0 + 0.2 * math.sin(t * 2)
        if math.hypot(player.x - g["poz"][0], player.z - g["poz"][1]) < 3.2:
            yakin_gorev = g

    # En yakın NPC
    yakin_npc = None
    en_kucuk = 4.0
    for n in NPCLER:
        d = math.hypot(player.x - n["x"], player.z - n["z"])
        if d < 10:
            n["entity"].look_at(Vec3(player.x, n["entity"].y, player.z))
        if d < en_kucuk:
            en_kucuk = d
            yakin_npc = n

    # Uzaklaşınca diyalog kapansın
    if dialog_npc is not None:
        if math.hypot(player.x - dialog_npc["x"], player.z - dialog_npc["z"]) > 7:
            dialog_kapat()

    # Ekrandaki ipucu
    metin = ""
    if not (harita_acik or hile_acik or imlec_modu) and dialog_npc is None:
        if yakin_gorev is not None:
            metin = "E: Sabunu al"
        elif yakin_npc is not None:
            metin = f"E: {yakin_npc['ad']} ile konuş"
    if metin != son_ipucu:
        son_ipucu = metin
        if metin:
            ipucu.text = metin
            ipucu.enabled = True
        else:
            ipucu.enabled = False

    # Haritalar
    mini.guncelle()
    if harita_acik:
        harita_buyuk.guncelle()

    # Düşersen başa dön
    if player.y < -10:
        player.position = (0, 2, -12)

app.run()