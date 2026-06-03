"""
╔══════════════════════════════════════════════════════════════════╗
║                    GEMBERCORE  V3.0                              ║
║          Antivirüs + Siber Koruma — Avast Tarzı Süit            ║
║   90+ Katman · Groq AI · GERÇEK Dosya Tarama · GERÇEK Ağ İzleme  ║
╚══════════════════════════════════════════════════════════════════╝
"""

import os,sys,json,time,threading,logging,platform,socket
import subprocess,random,hashlib,smtplib,sqlite3,base64,math,shutil,glob
from collections import defaultdict,deque,Counter
from datetime import datetime,timedelta
from dataclasses import dataclass,field
from typing import Optional,Callable,List,Dict,Set,Tuple
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import psutil,requests
# GUI kütüphaneleri opsiyonel — CLI modu bunları gerektirmez
try:
    import tkinter as tk
    from tkinter import ttk,scrolledtext,messagebox,filedialog
    import customtkinter as ctk
    GUI_VAR=True
except Exception:
    GUI_VAR=False
    tk=None; ctk=None

try:
    from groq import Groq; GROQ_VAR=True
except ImportError: GROQ_VAR=False
try:
    from sklearn.ensemble import IsolationForest
    from sklearn.preprocessing import StandardScaler
    import numpy as np; ML_VAR=True
except ImportError: ML_VAR=False
try:
    from cryptography.fernet import Fernet; KRIPTO_VAR=True
except ImportError: KRIPTO_VAR=False
try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler; WATCH_VAR=True
except ImportError: WATCH_VAR=False
try:
    from scapy.all import sniff,IP,TCP,UDP,ICMP; SCAPY_VAR=True
except Exception: SCAPY_VAR=False
try:
    import pefile; PE_VAR=True
except ImportError: PE_VAR=False
try:
    import pystray
    from PIL import Image as PILImage, ImageDraw as PILDraw; TRAY_VAR=True
except ImportError: TRAY_VAR=False
import zipfile,tarfile
try:
    import rarfile; RAR_VAR=True
except ImportError: RAR_VAR=False
try:
    import py7zr; SZ_VAR=True
except ImportError: SZ_VAR=False
try:
    import yara; YARA_VAR=True
except ImportError: YARA_VAR=False

def _env_oku():
    for yol in ['.env',os.path.join(os.path.dirname(os.path.abspath(__file__)),'.env')]:
        try:
            with open(yol,'rb') as f:
                icerik=f.read().decode('utf-8-sig').strip()
            for satir in icerik.splitlines():
                satir=satir.strip()
                if satir and not satir.startswith('#') and '=' in satir:
                    k,v=satir.split('=',1); os.environ.setdefault(k.strip(),v.strip())
            return
        except: continue
_env_oku()

logging.basicConfig(level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[logging.FileHandler("gembercore.log",encoding="utf-8"),logging.StreamHandler()])
log=logging.getLogger("GBC")

def yonetici_mi()->bool:
    try:
        if platform.system()=="Windows":
            import ctypes; return ctypes.windll.shell32.IsUserAnAdmin()!=0
        return os.geteuid()==0
    except: return False

# ── RENK PALETİ (Avast tarzı: koyu + turuncu/yeşil aksan) ──
R={
    "bg":"#0a0e14","panel":"#0f1620","kart":"#141d2b","kart2":"#18222f",
    "koyu":"#070b11","nav":"#0c121b","navsec":"#162130",
    "turuncu":"#ff7a00","turuncu2":"#ff9933","amber":"#ffb020",
    "yesil":"#3ddc84","yesil2":"#27c46e","kirmizi":"#ff4d4d","kirmizi2":"#e02e2e",
    "mavi":"#2a9df4","cyan":"#22d3ee","mor":"#a855f7","pembe":"#ec4899",
    "sari":"#ffd23f","metin":"#e6edf3","metin2":"#aeb9c4","soluk":"#5b6b7b",
    "sinir":"#1e2a3a","sinir2":"#26344a","beyaz":"#ffffff",
}
if GUI_VAR:
    ctk.set_appearance_mode("dark"); ctk.set_default_color_theme("dark-blue")

# ════════════════════════════════════════════════════════════════
#  BÖLÜM A — ANTİVİRÜS MOTORU (GERÇEK DOSYA TARAMA)
# ════════════════════════════════════════════════════════════════

# EICAR standart test imzası (zararsız — AV test etmek için EICAR'ın yayınladığı resmi dize)
EICAR=("X5O!P%@AP[4\\PZX54(P^)7CC)7}$"+"EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*")
EICAR_SHA="275a021bbfb6489e54d471899f7db9d1663fc695ec2fe2a2c4538aabf651fd0f"

@dataclass
class Tehdit:
    yol:str; ad:str; tip:str; seviye:str
    hash:str=""; boyut:int=0; sebep:str=""
    zaman:datetime=field(default_factory=datetime.now)
    karantina:bool=False

class ImzaVeritabani:
    """Hash + desen tabanlı imza veritabanı. Genişletilebilir."""
    def __init__(self,yol="imzalar.json"):
        self.yol=yol
        self.hashler:Set[str]={EICAR_SHA}
        self.desenler:List[bytes]=[
            EICAR.encode(),
            b"This program cannot be run in DOS mode\x00\x00ransom",
        ]
        self.supheli_uzanti={".exe",".scr",".bat",".cmd",".com",".pif",".vbs",
            ".js",".jar",".ps1",".hta",".cpl",".msi",".dll",".sys"}
        self.cift_uzanti=[".pdf.exe",".jpg.exe",".doc.exe",".png.scr",".txt.vbs",
            ".jpg.scr",".pdf.scr",".mp4.exe",".xls.exe"]
        self._yukle()
    def _yukle(self):
        try:
            with open(self.yol,"r",encoding="utf-8") as f:
                v=json.load(f)
            self.hashler|=set(v.get("hashler",[]))
            log.info(f"İmza DB yüklendi: {len(self.hashler)} hash")
        except: pass
    def kaydet(self):
        try:
            with open(self.yol,"w",encoding="utf-8") as f:
                json.dump({"hashler":sorted(self.hashler)},f,indent=2)
        except: pass
    def hash_var_mi(self,h)->bool: return h in self.hashler
    def desen_var_mi(self,veri:bytes)->Optional[str]:
        for d in self.desenler:
            if d in veri: return d[:24].decode(errors="ignore")
        return None

class VirusTotalIstemci:
    """Opsiyonel: hash ile VirusTotal sorgusu (dosya gönderilmez, sadece hash)."""
    def __init__(self):
        self.key=os.getenv("VIRUSTOTAL_KEY",""); self.aktif=bool(self.key)
        self.cache:Dict[str,dict]={}
    def sorgu(self,h)->Optional[dict]:
        if not self.aktif or not h: return None
        if h in self.cache: return self.cache[h]
        try:
            r=requests.get(f"https://www.virustotal.com/api/v3/files/{h}",
                headers={"x-apikey":self.key},timeout=10)
            if r.status_code==200:
                st=r.json().get("data",{}).get("attributes",{}).get("last_analysis_stats",{})
                sonuc={"zararli":st.get("malicious",0),"supheli":st.get("suspicious",0),
                       "temiz":st.get("harmless",0)}
                self.cache[h]=sonuc; return sonuc
        except: pass
        return None

class PEAnaliz:
    """Windows PE (.exe/.dll) statik analizi. pefile gerekir. İmzasız çalışır."""
    SUPHELI_IMPORT={
        "VirtualAllocEx","WriteProcessMemory","CreateRemoteThread","SetWindowsHookEx",
        "GetAsyncKeyState","GetKeyState","RegSetValueEx","URLDownloadToFile","WinExec",
        "ShellExecute","CreateProcess","OpenProcess","ReadProcessMemory","NtUnmapViewOfSection",
        "CryptEncrypt","CryptDecrypt","InternetOpen","HttpSendRequest","socket","connect",
        "AdjustTokenPrivileges","LookupPrivilegeValue","IsDebuggerPresent","CheckRemoteDebuggerPresent",
    }
    PACKER_SECTION={".upx",".aspack",".themida",".vmp",".enigma",".petite",".mpress","UPX0","UPX1"}
    def __init__(self): self.var=PE_VAR
    def analiz(self,yol)->Optional[dict]:
        if not self.var: return None
        try:
            pe=pefile.PE(yol,fast_load=True)
            pe.parse_data_directories(directories=[
                pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
            bulgu={"supheli_import":[],"packer":[],"imzasiz_alan":False,"skor":0,"notlar":[]}
            # Şüpheli import'lar
            if hasattr(pe,"DIRECTORY_ENTRY_IMPORT"):
                for dll in pe.DIRECTORY_ENTRY_IMPORT:
                    for imp in dll.imports:
                        if imp.name:
                            ad=imp.name.decode(errors="ignore")
                            for s in self.SUPHELI_IMPORT:
                                if s in ad and s not in bulgu["supheli_import"]:
                                    bulgu["supheli_import"].append(s)
            # Packer section'ları
            for s in pe.sections:
                ad=s.Name.decode(errors="ignore").strip("\x00").strip()
                for p in self.PACKER_SECTION:
                    if p.lower() in ad.lower(): bulgu["packer"].append(ad)
                # Yüksek entropili section (paketli)
                try:
                    if s.get_entropy()>7.4: bulgu["notlar"].append(f"{ad}: yüksek entropi")
                except: pass
            # Skor hesapla
            n=len(bulgu["supheli_import"])
            bulgu["skor"]=min(100, n*12 + len(bulgu["packer"])*25 + len(bulgu["notlar"])*8)
            pe.close()
            return bulgu
        except Exception:
            return None

class YaraMotoru:
    """YARA kural motoru — sektör standardı malware tespiti. yara-python gerekir.
    Kurallar 'yara_kurallari/' klasöründen yüklenir; yoksa yerleşik temel kurallar kullanılır."""
    YERLESIK = r'''
rule GBC_EICAR {
    strings: $e = "EICAR-STANDARD-ANTIVIRUS-TEST-FILE"
    condition: $e and filesize < 1024
}
rule GBC_Ransom_Note {
    strings:
        $a = "your files have been encrypted" nocase
        $b = "bitcoin" nocase
        $c = "decrypt" nocase
        $d = "pay" nocase
        $e = "wallet" nocase
    condition: ($a and $c) or (3 of them)
}
rule GBC_Suspicious_PowerShell {
    strings:
        $a = "FromBase64String" nocase
        $b = "-enc " nocase
        $c = "DownloadString" nocase
        $d = "IEX" nocase
        $e = "Invoke-Expression" nocase
        $f = "Net.WebClient" nocase
    condition: 3 of them
}
rule GBC_Reverse_Shell_Script {
    strings:
        $a = "cmd.exe /c" nocase
        $b = "/bin/sh"
        $c = "nc -e" nocase
        $d = "reverse_tcp" nocase
        $e = "bash -i" nocase
    condition: 2 of them and filesize < 500KB
}
rule GBC_Webshell_PHP {
    strings:
        $php = "<?php" nocase
        $a = "eval(" nocase
        $b = "base64_decode" nocase
        $c = "shell_exec" nocase
        $d = "system(" nocase
        $e = "passthru(" nocase
    condition: $php and 2 of ($a,$b,$c,$d,$e) and filesize < 500KB
}
'''
    def __init__(self):
        self.var=YARA_VAR; self.rules=None; self.kural_sayisi=0
        if self.var: self._derle()
    def _derle(self):
        try:
            kok=os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else os.getcwd()
            klas=os.path.join(kok,"yara_kurallari")
            dosyalar={}
            if os.path.isdir(klas):
                for f in os.listdir(klas):
                    if f.endswith((".yar",".yara")):
                        dosyalar[f]=os.path.join(klas,f)
            if dosyalar:
                self.rules=yara.compile(filepaths=dosyalar)
                self.kural_sayisi=len(dosyalar)
            else:
                self.rules=yara.compile(source=self.YERLESIK)
                self.kural_sayisi=self.YERLESIK.count("rule ")
        except Exception as e:
            log.warning(f"YARA derleme: {e}"); self.var=False
    def tara(self,yol)->List[str]:
        if not self.var or not self.rules: return []
        try:
            return [m.rule for m in self.rules.match(yol,timeout=15)]
        except Exception:
            return []
    def durum(self)->str:
        if not YARA_VAR: return "✗ yara-python yüklü değil"
        return f"✓ YARA — {self.kural_sayisi} kural" if self.var else "✗ YARA derleme hatası"

class BeyazListe:
    """Güvenilir yazılımları (oyunlar, launcher'lar, emülatörler) yanlış alarmdan korur."""
    # Yol parçaları (küçük harfle) — dosya yolu bunlardan birini içeriyorsa güvenilir sayılır
    GUVENLI_YOLLAR=[
        # Steam ve oyun kütüphaneleri
        r"\steam\steamapps\common", r"\steamapps\common", r"\program files (x86)\steam",
        r"\steamlibrary\steamapps", r"\program files\steam",
        # Riot Games (League of Legends, Valorant)
        r"\riot games", r"\league of legends", r"\valorant", r"\riot client",
        # Epic Games
        r"\program files\epic games", r"\program files (x86)\epic games", r"\epic games",
        # EA / Ubisoft / GOG / Battle.net / Xbox
        r"\ea games", r"\origin games", r"\ubisoft", r"\gog galaxy\games",
        r"\battle.net", r"\program files\windowsapps", r"\xboxgames",
        # Emülatörler — SADECE GameLoop ve BlueStacks
        r"\txgameassistant", r"\gameloop", r"\bluestacks_nxt", r"\bluestacks",
        r"\programdata\bluestacks_nxt",
        # İşletim sistemi ve güvenilir sistem klasörleri
        r"\windows\system32", r"\windows\syswow64", r"\windows\winsxs",
        # Program kendi klasörü (gembercore)
        r"\gembercore\platform-tools",
    ]
    # Güvenilir dosya adları (launcher / oyun çekirdek dosyaları)
    GUVENLI_ADLAR={
        "steam.exe","steamwebhelper.exe","steamservice.exe","gameoverlayui.exe",
        "riotclientservices.exe","riotclientux.exe","leagueclient.exe","leagueclientux.exe",
        "league of legends.exe","valorant.exe","valorant-win64-shipping.exe","vgc.exe",
        "epicgameslauncher.exe","gameloop.exe","aow_exe.exe","androidemulatorx86.exe",
        "hd-player.exe","bluestacks.exe","hd-agent.exe","bstksvc.exe","bluestacksservices.exe",
        "discord.exe","spotify.exe","chrome.exe","msedge.exe","firefox.exe","explorer.exe",
        "adb.exe","fastboot.exe","mediacreationtool.exe","mediacreationtool_22h2.exe",
        "autohotkey.exe","ahk_clicker.exe","python.exe","pythonw.exe","python3.exe",
        "code.exe","devenv.exe","notepad++.exe","winrar.exe","7z.exe","git.exe",
        "obs64.exe","vlc.exe","gimp.exe","audacity.exe","handbrake.exe",
    }
    def __init__(self,yol="beyazliste.json"):
        self.yol=yol; self.kullanici_yollari=[]; self.kullanici_hashler=set()
        self.imza_kontrol=False  # dijital imza doğrulaması (Windows, yavaş — varsayılan kapalı)
        self._imza_cache={}
        self._yukle()
    def _yukle(self):
        try:
            with open(self.yol,"r",encoding="utf-8") as f: v=json.load(f)
            self.kullanici_yollari=v.get("yollar",[])
            self.kullanici_hashler=set(v.get("hashler",[]))
            self.imza_kontrol=v.get("imza_kontrol",False)
        except: pass
    def kaydet(self):
        try:
            with open(self.yol,"w",encoding="utf-8") as f:
                json.dump({"yollar":self.kullanici_yollari,
                    "hashler":sorted(self.kullanici_hashler),
                    "imza_kontrol":self.imza_kontrol},f,ensure_ascii=False,indent=2)
        except: pass
    def ekle_yol(self,y):
        y=y.strip().lower()
        if y and y not in self.kullanici_yollari: self.kullanici_yollari.append(y); self.kaydet()
    def ekle_hash(self,h):
        if h: self.kullanici_hashler.add(h); self.kaydet()
    def _imza_gecerli(self,yol)->bool:
        if platform.system()!="Windows": return False
        if yol in self._imza_cache: return self._imza_cache[yol]
        try:
            r=subprocess.run(["powershell","-NoProfile","-Command",
                f"(Get-AuthenticodeSignature -LiteralPath '{yol}').Status"],
                capture_output=True,text=True,timeout=8)
            gecerli="Valid" in r.stdout
            self._imza_cache[yol]=gecerli; return gecerli
        except: return False
    def guvenli_mi(self,yol,h="")->bool:
        d=yol.lower().replace("/","\\")
        # Dosya adı kontrolü (cross-platform: hem / hem \ ayırıcı olarak dene)
        dosya_adi=d.rsplit("\\",1)[-1].rsplit("/",1)[-1]
        if dosya_adi in self.GUVENLI_ADLAR: return True
        for p in self.GUVENLI_YOLLAR:
            if p in d: return True
        for p in self.kullanici_yollari:
            if p in d: return True
        if h and h in self.kullanici_hashler: return True
        if self.imza_kontrol and self._imza_gecerli(yol): return True
        return False

class DosyaTarayici:
    """GERÇEK dosya tarayıcı: hash + imza + desen + sezgisel (heuristik)."""
    ATLA_KLASOR={"$Recycle.Bin","System Volume Information","Windows\\WinSxS",
                 "node_modules",".git","__pycache__","karantina","platform-tools","eicar_test"}
    MAX_BOYUT=150*1024*1024
    # Kendi dosyalarını atla (gembercore*.py, .env, .db, .log)
    ATLA_DOSYA={"gembercore_v3.py","gembercore.py","gember_ai.py","gembercore.db",
                "gembercore.log",".env","imzalar.json","beyazliste.json"}
    def __init__(self,imza:ImzaVeritabani,vt:VirusTotalIstemci=None,beyaz:"BeyazListe"=None,
                 pe:"PEAnaliz"=None,yara_m:"YaraMotoru"=None):
        self.imza=imza; self.vt=vt; self.beyaz=beyaz or BeyazListe()
        self.pe=pe; self.yara=yara_m
        self.dur=False; self.hassasiyet="orta"  # dusuk / orta / yuksek
        self.taranan=0; self.tehdit_sayisi=0; self.atlanan=0
    def _hash(self,yol)->str:
        h=hashlib.sha256()
        try:
            with open(yol,"rb") as f:
                for blok in iter(lambda:f.read(65536),b""): h.update(blok)
            return h.hexdigest()
        except: return ""
    def _entropi(self,veri:bytes)->float:
        if not veri: return 0.0
        s=Counter(veri); l=len(veri)
        return -sum((c/l)*math.log2(c/l) for c in s.values())
    def dosya_tara(self,yol)->Optional[Tehdit]:
        try:
            if not os.path.isfile(yol): return None
            boyut=os.path.getsize(yol)
            ad=os.path.basename(yol); duz=ad.lower()
            # Kendi dosyalarını atla
            if duz in self.ATLA_DOSYA: self.atlanan+=1; return None
            if boyut>self.MAX_BOYUT: return None
            # Arşiv mi? -> içini tara
            if duz.endswith((".zip",".rar",".7z",".tar",".gz",".tgz")):
                ar=self._arsiv_tara(yol)
                if ar: return ar
                return None
            h=self._hash(yol)
            # 1) BİLİNEN ZARARLI HASH — beyaz liste bile olsa yakalanır
            if h and self.imza.hash_var_mi(h):
                return Tehdit(yol,ad,"Malware.Known","KRİTİK",hash=h,boyut=boyut,
                    sebep="Bilinen zararlı imza (hash eşleşmesi)")
            # 2) ZARARLI DESEN (EICAR vb.) — beyaz liste bile olsa yakalanır
            if boyut<5*1024*1024:
                try:
                    with open(yol,"rb") as f: veri=f.read()
                except: veri=b""
                d=self.imza.desen_var_mi(veri)
                if d: return Tehdit(yol,ad,"Malware.Pattern","KRİTİK",hash=h,
                    boyut=boyut,sebep=f"Zararlı desen: {d}")
            else: veri=b""
            # 3) BEYAZ LİSTE — güvenilir oyun/launcher/emülatör ise sezgiselleri atla
            if self.beyaz and self.beyaz.guvenli_mi(yol,h):
                self.atlanan+=1; return None
            # 3b) YARA kuralları (beyaz listeden sonra — meşru dosyaları YARA'ya sokmaz)
            if self.yara and self.yara.var:
                eslesme=self.yara.tara(yol)
                if eslesme:
                    return Tehdit(yol,ad,"YARA."+eslesme[0],"KRİTİK",hash=h,boyut=boyut,
                        sebep=f"YARA kuralı eşleşti: {', '.join(eslesme[:3])}")
            # 3b) PE statik analizi (orta+ hassasiyette, exe/dll için)
            if self.pe and self.pe.var and self.hassasiyet in ("orta","yuksek"):
                uz=os.path.splitext(duz)[1]
                if uz in {".exe",".dll",".scr",".sys"}:
                    peb=self.pe.analiz(yol)
                    if peb:
                        esik=75 if self.hassasiyet=="orta" else 55
                        if peb["skor"]>=esik:
                            detay=[]
                            if peb["supheli_import"]: detay.append(f"riskli API: {', '.join(peb['supheli_import'][:4])}")
                            if peb["packer"]: detay.append(f"packer: {', '.join(peb['packer'][:2])}")
                            sev="KRİTİK" if peb["skor"]>=80 else "YÜKSEK" if peb["skor"]>=60 else "ORTA"
                            return Tehdit(yol,ad,"PE.Suspicious",sev,hash=h,boyut=boyut,
                                sebep=f"PE analizi (skor {peb['skor']}): "+" | ".join(detay))
            # 4) Çift uzantı (düşük hassasiyette atlanır)
            if self.hassasiyet in ("orta","yuksek"):
                for ce in self.imza.cift_uzanti:
                    if duz.endswith(ce):
                        return Tehdit(yol,ad,"Trojan.DoubleExt","YÜKSEK",
                            boyut=boyut,sebep=f"Çift uzantı: {ce}")
            # 5) VirusTotal (orta+ ve hash varsa)
            if self.hassasiyet in ("orta","yuksek") and self.vt and self.vt.aktif and h:
                vt=self.vt.sorgu(h)
                if vt and vt["zararli"]>=3:
                    return Tehdit(yol,ad,"VT.Malicious","KRİTİK",hash=h,boyut=boyut,
                        sebep=f"VirusTotal: {vt['zararli']} motor zararlı dedi")
            # 6) Entropi sezgisi — SADECE yüksek hassasiyette (yanlış alarmı önlemek için)
            if self.hassasiyet=="yuksek" and veri and len(veri)>1024:
                uz=os.path.splitext(duz)[1]
                if uz in {".exe",".dll",".scr"}:
                    ent=self._entropi(veri[:65536])
                    if ent>7.4:
                        return Tehdit(yol,ad,"Heuristic.Packed","ORTA",hash=h,
                            boyut=boyut,sebep=f"Yüksek entropi ({ent:.1f}) — paketlenmiş/şifreli şüpheli")
        except: pass
        return None
    def _arsiv_tara(self,yol)->Optional[Tehdit]:
        """Arşiv (zip/rar/7z/tar) içini geçici klasöre açıp tarar."""
        import tempfile
        ad=os.path.basename(yol); duz=yol.lower()
        gecici=tempfile.mkdtemp(prefix="gbc_ar_")
        try:
            cikarilan=False
            if duz.endswith(".zip"):
                with zipfile.ZipFile(yol) as z:
                    # Zip bomba koruması: toplam açılmış boyut sınırı
                    toplam=sum(i.file_size for i in z.infolist())
                    if toplam>500*1024*1024:
                        return Tehdit(yol,ad,"Archive.ZipBomb","YÜKSEK",boyut=os.path.getsize(yol),
                            sebep=f"Zip bomba şüphesi: açılınca {toplam//1024//1024} MB")
                    z.extractall(gecici); cikarilan=True
            elif duz.endswith((".tar",".gz",".tgz")):
                with tarfile.open(yol) as t: t.extractall(gecici); cikarilan=True
            elif duz.endswith(".rar") and RAR_VAR:
                with rarfile.RarFile(yol) as r: r.extractall(gecici); cikarilan=True
            elif duz.endswith(".7z") and SZ_VAR:
                with py7zr.SevenZipFile(yol,mode="r") as z: z.extractall(gecici); cikarilan=True
            elif duz.endswith(".rar") and not RAR_VAR:
                return None  # rarfile yok, sessizce atla
            elif duz.endswith(".7z") and not SZ_VAR:
                return None
            if not cikarilan: return None
            # Açılan dosyaları tara
            for dizin,_,dosyalar in os.walk(gecici):
                for d in dosyalar:
                    ic_yol=os.path.join(dizin,d)
                    t=self.dosya_tara(ic_yol)
                    if t:
                        t.yol=f"{yol} → {d}"  # arşiv içi olduğunu belirt
                        t.sebep=f"[Arşiv içinde] {t.sebep}"
                        return t
        except Exception:
            return None
        finally:
            try:
                import shutil; shutil.rmtree(gecici,ignore_errors=True)
            except: pass
        return None
    def klasor_tara(self,kok,ilerleme=None,bulundu=None):
        self.dur=False; self.taranan=0; self.tehdit_sayisi=0
        for dizin,klasorler,dosyalar in os.walk(kok):
            if self.dur: break
            klasorler[:]=[k for k in klasorler if k not in self.ATLA_KLASOR]
            for d in dosyalar:
                if self.dur: break
                yol=os.path.join(dizin,d)
                self.taranan+=1
                if ilerleme and self.taranan%15==0: ilerleme(self.taranan,yol)
                t=self.dosya_tara(yol)
                if t:
                    self.tehdit_sayisi+=1
                    if bulundu: bulundu(t)
        if ilerleme: ilerleme(self.taranan,"TAMAM")

class Karantina:
    """Tespit edilen dosyayı çalışamaz hale getirip VERİTABANINDA saklar (geri alınabilir).
    Artık ayrı C: klasörü yerine gembercore.db içinde tutulur."""
    def __init__(self,db_yol="gembercore.db"):
        self.db_yol=db_yol
        self._kur()
        # Eski klasör tabanlı kayıtları otomatik içeri aktar (varsa)
        self._eski_goc()
    def _kur(self):
        try:
            with sqlite3.connect(self.db_yol) as c:
                c.execute("""CREATE TABLE IF NOT EXISTS karantina(
                    kid TEXT PRIMARY KEY, orijinal TEXT, ad TEXT, tip TEXT,
                    seviye TEXT, sebep TEXT, zaman TEXT, hash TEXT,
                    boyut INTEGER, veri BLOB)""")
                c.commit()
        except Exception as e: log.error(f"Karantina DB: {e}")
    def _eski_goc(self):
        eski=os.path.join("karantina","_kayit.json")
        if not os.path.exists(eski): return
        try:
            with open(eski,"r",encoding="utf-8") as f: kayit=json.load(f)
            for kid,o in kayit.items():
                qbin=os.path.join("karantina",kid+".qbin")
                veri=b""
                if os.path.exists(qbin):
                    with open(qbin,"rb") as f: veri=f.read()
                with sqlite3.connect(self.db_yol) as c:
                    c.execute("INSERT OR IGNORE INTO karantina VALUES(?,?,?,?,?,?,?,?,?,?)",
                        (kid,o.get("orijinal",""),o.get("ad",""),o.get("tip",""),
                         o.get("seviye",""),o.get("sebep",""),o.get("zaman",""),"",len(veri),veri))
                    c.commit()
            os.rename(eski,eski+".aktarildi")
            log.info("Eski karantina kayıtları DB'ye aktarıldı")
        except Exception as e: log.warning(f"Karantina göç: {e}")
    @property
    def ogeler(self)->dict:
        """Geriye uyumluluk için sözlük arayüzü."""
        sonuc={}
        try:
            with sqlite3.connect(self.db_yol) as c:
                for r in c.execute("SELECT kid,orijinal,ad,tip,seviye,sebep,zaman FROM karantina"):
                    sonuc[r[0]]={"orijinal":r[1],"ad":r[2],"tip":r[3],
                        "seviye":r[4],"sebep":r[5],"zaman":r[6]}
        except: pass
        return sonuc
    def ekle(self,t:Tehdit)->bool:
        try:
            kid=hashlib.md5(f"{t.yol}{time.time()}".encode()).hexdigest()[:12]
            with open(t.yol,"rb") as f: veri=f.read()
            sifreli=bytes(b^0x55 for b in veri)  # XOR ile etkisizleştir
            with sqlite3.connect(self.db_yol) as c:
                c.execute("INSERT OR REPLACE INTO karantina VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (kid,t.yol,t.ad,t.tip,t.seviye,t.sebep,t.zaman.isoformat(),
                     getattr(t,"hash",""),len(veri),sifreli))
                c.commit()
            os.remove(t.yol)
            return True
        except Exception as e:
            log.error(f"Karantina hata: {e}"); return False
    def geri_yukle(self,kid)->bool:
        try:
            with sqlite3.connect(self.db_yol) as c:
                r=c.execute("SELECT orijinal,veri FROM karantina WHERE kid=?",(kid,)).fetchone()
                if not r: return False
                orijinal,sifreli=r
                with open(orijinal,"wb") as f: f.write(bytes(b^0x55 for b in sifreli))
                c.execute("DELETE FROM karantina WHERE kid=?",(kid,)); c.commit()
            return True
        except Exception as e: log.error(f"Geri yükleme: {e}"); return False
    def sil(self,kid)->bool:
        try:
            with sqlite3.connect(self.db_yol) as c:
                c.execute("DELETE FROM karantina WHERE kid=?",(kid,)); c.commit()
            return True
        except: return False
    def tumunu_temizle(self)->int:
        try:
            with sqlite3.connect(self.db_yol) as c:
                n=c.execute("SELECT COUNT(*) FROM karantina").fetchone()[0]
                c.execute("DELETE FROM karantina"); c.commit()
            return n
        except: return 0
    def detay(self,kid)->dict:
        try:
            with sqlite3.connect(self.db_yol) as c:
                r=c.execute("SELECT kid,orijinal,ad,tip,seviye,sebep,zaman,hash,boyut FROM karantina WHERE kid=?",
                    (kid,)).fetchone()
                if r: return {"kid":r[0],"orijinal":r[1],"ad":r[2],"tip":r[3],"seviye":r[4],
                    "sebep":r[5],"zaman":r[6],"hash":r[7],"boyut":r[8]}
        except: pass
        return {}
    def boyut(self)->int:
        try:
            with sqlite3.connect(self.db_yol) as c:
                r=c.execute("SELECT SUM(boyut) FROM karantina").fetchone()[0]
                return r or 0
        except: return 0

class TehditLogDB:
    """Tüm tespit edilen tehditleri/uygulamaları veritabanında loglar."""
    def __init__(self,db_yol="gembercore.db"):
        self.db_yol=db_yol; self._kur()
    def _kur(self):
        try:
            with sqlite3.connect(self.db_yol) as c:
                c.execute("""CREATE TABLE IF NOT EXISTS tehdit_log(
                    id INTEGER PRIMARY KEY AUTOINCREMENT, zaman TEXT, ad TEXT,
                    tip TEXT, seviye TEXT, sebep TEXT, yol TEXT, hash TEXT,
                    kaynak TEXT, durum TEXT, aciklama TEXT)""")
                c.commit()
        except Exception as e: log.error(f"TehditLog DB: {e}")
    def ekle(self,t:Tehdit,kaynak="tarama",durum="tespit",aciklama=""):
        try:
            with sqlite3.connect(self.db_yol) as c:
                c.execute("INSERT INTO tehdit_log VALUES(NULL,?,?,?,?,?,?,?,?,?,?)",
                    (t.zaman.isoformat(),t.ad,t.tip,t.seviye,t.sebep,t.yol,
                     getattr(t,"hash",""),kaynak,durum,aciklama))
                c.commit()
        except: pass
    def liste(self,limit=500,filtre=None)->list:
        try:
            with sqlite3.connect(self.db_yol) as c:
                q="SELECT id,zaman,ad,tip,seviye,sebep,yol,kaynak,durum,aciklama FROM tehdit_log"
                if filtre: q+=f" WHERE seviye='{filtre}'"
                q+=" ORDER BY id DESC LIMIT ?"
                return c.execute(q,(limit,)).fetchall()
        except: return []
    def durum_guncelle(self,log_id,durum):
        try:
            with sqlite3.connect(self.db_yol) as c:
                c.execute("UPDATE tehdit_log SET durum=? WHERE id=?",(durum,log_id)); c.commit()
        except: pass
    def aciklama_guncelle(self,log_id,aciklama):
        try:
            with sqlite3.connect(self.db_yol) as c:
                c.execute("UPDATE tehdit_log SET aciklama=? WHERE id=?",(aciklama,log_id)); c.commit()
        except: pass
    def sil(self,log_id):
        try:
            with sqlite3.connect(self.db_yol) as c:
                c.execute("DELETE FROM tehdit_log WHERE id=?",(log_id,)); c.commit()
        except: pass
    def temizle(self):
        try:
            with sqlite3.connect(self.db_yol) as c:
                c.execute("DELETE FROM tehdit_log"); c.commit()
        except: pass
    def istatistik(self)->dict:
        try:
            with sqlite3.connect(self.db_yol) as c:
                t=c.execute("SELECT COUNT(*) FROM tehdit_log").fetchone()[0]
                k=c.execute("SELECT COUNT(*) FROM tehdit_log WHERE seviye='KRİTİK'").fetchone()[0]
                y=c.execute("SELECT COUNT(*) FROM tehdit_log WHERE seviye='YÜKSEK'").fetchone()[0]
            return {"toplam":t,"kritik":k,"yuksek":y}
        except: return {"toplam":0,"kritik":0,"yuksek":0}

class BellekTarayici:
    """Çalışan işlemlerin bellek bölgelerinde şüpheli imza arar (RAM taraması).
    Tam erişim için yönetici gerekir. ADB/kernel değil — Windows API ile process belleği."""
    SUPHELI_IMZA=[b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE",b"meterpreter",b"reverse_tcp",
        b"/bin/sh",b"cmd.exe /c",b"powershell -enc",b"FromBase64String",
        b"VirtualAllocEx",b"WriteProcessMemory",b"CreateRemoteThread"]
    def __init__(self): self.win=platform.system()=="Windows"
    def tara(self,ilerleme:Callable=None)->List[dict]:
        sonuc=[]; islemler=list(psutil.process_iter(["pid","name"]))
        n=len(islemler)
        for i,p in enumerate(islemler):
            try:
                if ilerleme and i%10==0: ilerleme(i+1,n,p.info["name"])
                pid=p.info["pid"]; ad=p.info["name"]
                if pid<=4: continue
                bulgular=self._process_tara(pid)
                if bulgular:
                    sonuc.append({"pid":pid,"ad":ad,"imzalar":bulgular,
                        "risk":min(100,len(bulgular)*30)})
            except (psutil.NoSuchProcess,psutil.AccessDenied): continue
            except: continue
        return sonuc
    def _process_tara(self,pid)->List[str]:
        """Windows'ta process belleğini okuyup imza arar. Yönetici gerekir."""
        if not self.win: return []
        bulunan=[]
        try:
            import ctypes
            from ctypes import wintypes
            PROCESS_VM_READ=0x0010; PROCESS_QUERY_INFORMATION=0x0400
            k32=ctypes.windll.kernel32
            h=k32.OpenProcess(PROCESS_VM_READ|PROCESS_QUERY_INFORMATION,False,pid)
            if not h: return []
            try:
                mbi_addr=0; max_adres=0x7FFFFFFF0000
                class MBI(ctypes.Structure):
                    _fields_=[("BaseAddress",ctypes.c_void_p),("AllocationBase",ctypes.c_void_p),
                        ("AllocationProtect",wintypes.DWORD),("RegionSize",ctypes.c_size_t),
                        ("State",wintypes.DWORD),("Protect",wintypes.DWORD),("Type",wintypes.DWORD)]
                mbi=MBI(); okunan_bolge=0
                while mbi_addr<max_adres and okunan_bolge<200:  # ilk 200 bölge (performans)
                    r=k32.VirtualQueryEx(h,ctypes.c_void_p(mbi_addr),ctypes.byref(mbi),ctypes.sizeof(mbi))
                    if not r: break
                    # Sadece okunabilir, commit edilmiş bölgeler
                    if mbi.State==0x1000 and mbi.Protect in (0x02,0x04,0x20,0x40) and mbi.RegionSize<10*1024*1024:
                        buf=ctypes.create_string_buffer(min(mbi.RegionSize,1024*1024))
                        okundu=ctypes.c_size_t(0)
                        if k32.ReadProcessMemory(h,ctypes.c_void_p(mbi_addr),buf,len(buf),ctypes.byref(okundu)):
                            veri=buf.raw[:okundu.value]
                            for imza in self.SUPHELI_IMZA:
                                if imza in veri and imza.decode(errors="ignore") not in bulunan:
                                    bulunan.append(imza.decode(errors="ignore"))
                        okunan_bolge+=1
                    mbi_addr+=mbi.RegionSize if mbi.RegionSize>0 else 0x1000
            finally:
                k32.CloseHandle(h)
        except: pass
        return bulunan

class GercekZamanliKoruma:
    """watchdog ile yeni/değişen dosyaları anında tarar."""
    def __init__(self,tarayici:DosyaTarayici,bulundu:Callable):
        self.tarayici=tarayici; self.bulundu=bulundu
        self.observer=None; self.aktif=False; self.izlenen=[]
    def baslat(self,yollar:List[str])->bool:
        if not WATCH_VAR: return False
        try:
            self.observer=Observer()
            tarayici=self.tarayici; bulundu=self.bulundu
            class H(FileSystemEventHandler):
                def on_created(self,e):
                    if not e.is_directory:
                        t=tarayici.dosya_tara(e.src_path)
                        if t: bulundu(t)
                def on_modified(self,e):
                    if not e.is_directory:
                        t=tarayici.dosya_tara(e.src_path)
                        if t: bulundu(t)
            for y in yollar:
                if os.path.isdir(y):
                    self.observer.schedule(H(),y,recursive=True); self.izlenen.append(y)
            self.observer.start(); self.aktif=True; return True
        except Exception as e:
            log.error(f"Gerçek zamanlı koruma: {e}"); return False
    def durdur(self):
        try:
            if self.observer: self.observer.stop(); self.observer.join(timeout=2)
        except: pass
        self.aktif=False

class USBIzleyici:
    """Yeni takılan cihaz tespiti: telefon (MTP/Android/iPhone) ve USB bellek algılar,
    klavye/mouse/HID cihazlarını YOK SAYAR. PC'de uyarı verir. ADB gerekmez."""
    # Telefon işaretçileri (cihaz adında geçen kelimeler)
    TELEFON_KELIME=["phone","android","samsung","xiaomi","redmi","huawei","oppo","vivo",
        "realme","oneplus","poco","honor","pixel","nexus","iphone","apple mobile",
        "mtp","portable device","galaxy","mi ","tecno","infinix","motorola","nokia"]
    # Yok sayılacaklar (klavye, mouse, hub, kamera vb.)
    YOKSAY_KELIME=["keyboard","mouse","klavye","hid","composite","hub","controller",
        "webcam","camera","audio","speaker","headset","receiver","touchpad","pointing"]
    def __init__(self,cb:Callable,pc_uyari:Callable=None):
        self.cb=cb              # cb(yol)  -> sürücü harfi varsa tarama için
        self.pc_uyari=pc_uyari  # pc_uyari(tip, ad, surucu) -> sadece bildirim/uyarı
        self.calisiyor=False
        self.win=platform.system()=="Windows"
        self.mevcut_disk=self._diskler()
        self.mevcut_pnp=self._pnp_cihazlar()
    def _diskler(self)->Set[str]:
        try: return {p.device for p in psutil.disk_partitions(all=False)}
        except: return set()
    def _pnp_cihazlar(self)->Dict[str,str]:
        """Windows'taki bağlı cihazları {id: ad} olarak döndürür (PnP)."""
        if not self.win: return {}
        try:
            r=subprocess.run(["powershell","-NoProfile","-Command",
                "Get-PnpDevice -PresentOnly | Where-Object {$_.Status -eq 'OK'} | "
                "Select-Object -Property InstanceId,FriendlyName,Class | ConvertTo-Json -Compress"],
                capture_output=True,text=True,timeout=12,encoding="utf-8",errors="ignore")
            if r.returncode!=0 or not r.stdout.strip(): return {}
            veri=json.loads(r.stdout)
            if isinstance(veri,dict): veri=[veri]
            sonuc={}
            for c in veri:
                iid=c.get("InstanceId","") or ""
                ad=(c.get("FriendlyName") or "").strip()
                sinif=(c.get("Class") or "").strip()
                if iid and ad: sonuc[iid]=f"{ad}||{sinif}"
            return sonuc
        except: return {}
    def _tip_belirle(self,ad,sinif)->Optional[str]:
        d=ad.lower(); s=sinif.lower()
        # Önce yok sayılacaklar
        for k in self.YOKSAY_KELIME:
            if k in d or k in s: return None
        if s in ("keyboard","mouse","hidclass","system","net","monitor","printer"): return None
        # Telefon mu?
        for k in self.TELEFON_KELIME:
            if k in d: return "telefon"
        if s in ("wpd","portabledevices"): return "telefon"  # Windows Portable Device = telefon/kamera
        # USB bellek mi?
        if s in ("diskdrive","usb") and ("usb" in d or "flash" in d or "storage" in d or "mass" in d):
            return "usb_bellek"
        return None
    def baslat(self):
        self.calisiyor=True
        threading.Thread(target=self._dongu,daemon=True).start()
    def _dongu(self):
        while self.calisiyor:
            time.sleep(3)
            if not self.calisiyor: break
            # 1) Sürücü harfli yeni disk (eski usul USB bellek / sürücü veren telefon)
            yeni_disk=self._diskler()
            for d in yeni_disk-self.mevcut_disk:
                if self.pc_uyari: self.pc_uyari("usb_bellek",d,d)
                if self.cb: self.cb(d)  # sürücü harfi var -> taranabilir
            self.mevcut_disk=yeni_disk
            # 2) PnP cihaz değişimi (telefon MTP modunda -> sürücü harfi YOK)
            if self.win:
                yeni_pnp=self._pnp_cihazlar()
                for iid,bilgi in yeni_pnp.items():
                    if iid not in self.mevcut_pnp:
                        ad,_,sinif=bilgi.partition("||")
                        tip=self._tip_belirle(ad,sinif)
                        if tip and self.pc_uyari:
                            self.pc_uyari(tip,ad,None)  # sürücü harfi yok -> sadece uyarı
                if yeni_pnp: self.mevcut_pnp=yeni_pnp
    def durdur(self): self.calisiyor=False

class ADBTelefon:
    """ADB ile GERÇEK telefon taraması. adb.exe gerekir (kurulum yok, tek dosya).
    Telefonda 'USB hata ayıklama' açık olmalı. ADB yoksa nazikçe bilgilendirir."""
    KOTU_PAKETLER={
        "com.metasploit.stage","com.ahmyth.mine","com.example.androrat",
        "com.spynote.payload","com.cerberus.client","com.android.system.tool.fake",
    }
    SUPHELI_KELIME=["spy","hack","rat","keylog","stealer","cheat","crack","mod.apk",
        "inject","exploit","payload","tracker","monitor.hidden"]
    GUVENLI_PAKETLER={
        "com.whatsapp","com.instagram.android","com.spotify.music","com.google.android.youtube",
        "com.riotgames.league.wildrift","com.miHoYo.GenshinImpact","com.activision.callofduty.shooter",
        "com.supercell.clashofclans","com.king.candycrushsaga","com.roblox.client",
        "com.mojang.minecraftpe","com.tencent.ig","com.dts.freefireth","com.facebook.katana",
        "com.twitter.android","org.telegram.messenger","com.discord","com.netflix.mediaclient",
    }
    OYUN_KELIME=["game","games","oyun","play","mihoyo","supercell","riot","gameloft",
        "ea.","ubisoft","tencent.ig","freefire","minecraft","roblox","pubg","clash"]
    def __init__(self):
        self.adb=self._adb_bul()
        self.var=bool(self.adb)
    def _adb_bul(self)->Optional[str]:
        try: kok=os.path.dirname(os.path.abspath(__file__))
        except: kok=os.getcwd()
        adaylar=[os.path.join(kok,"adb.exe"),
                 os.path.join(kok,"platform-tools","adb.exe"),
                 os.path.join(kok,"adb"),
                 os.path.join(kok,"platform-tools","adb")]
        for a in adaylar:
            if os.path.isfile(a): return a
        try:
            r=subprocess.run(["adb","version"],capture_output=True,timeout=6)
            if r.returncode==0: return "adb"
        except: pass
        return None
    def _calistir(self,*args,timeout=30)->Tuple[int,str]:
        try:
            r=subprocess.run([self.adb,*args],capture_output=True,text=True,
                timeout=timeout,encoding="utf-8",errors="ignore",
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            return r.returncode,(r.stdout or "")+("\n"+r.stderr if r.stderr else "")
        except Exception as e:
            return -1,str(e)
    def cihaz_bagli_mi(self)->Tuple[bool,str]:
        if not self.var: return False,"adb.exe bulunamadı"
        rc,out=self._calistir("devices",timeout=10)
        if rc!=0: return False,"adb çalıştırılamadı"
        if [s for s in out.splitlines() if "\tdevice" in s]: return True,"bağlı"
        if "unauthorized" in out: return False,"Telefonda izin penceresini ONAYLA (USB hata ayıklamaya izin ver)"
        return False,"Cihaz yok — USB hata ayıklama açık mı?"
    def bildirim_gonder(self,baslik,mesaj)->bool:
        if not self.var: return False
        rc,_=self._calistir("shell","cmd","notification","post","-S","bigtext","-t",
            baslik,"GembercoreTag",mesaj,timeout=15)
        if rc==0: return True
        rc,_=self._calistir("shell","su","-c",f'cmd notification post -t "{baslik}" gbc "{mesaj}"',timeout=15)
        return rc==0
    def paketleri_listele(self)->List[str]:
        rc,out=self._calistir("shell","pm","list","packages","-3",timeout=40)
        if rc!=0: return []
        return sorted(s.replace("package:","").strip() for s in out.splitlines() if s.startswith("package:"))
    def tara(self,ilerleme:Callable=None)->Dict[str,list]:
        sonuc={"kritik":[],"oyun_uygulama":[],"dusuk":[]}
        paketler=self.paketleri_listele()
        n=len(paketler)
        for i,p in enumerate(paketler):
            if ilerleme: ilerleme(i+1,n,p)
            pl=p.lower()
            if p in self.KOTU_PAKETLER:
                sonuc["kritik"].append((p,"Bilinen zararlı uygulama")); continue
            supheli=next((k for k in self.SUPHELI_KELIME if k in pl),None)
            if supheli:
                sonuc["kritik"].append((p,f"Şüpheli içerik: '{supheli}'")); continue
            if p in self.GUVENLI_PAKETLER or any(k in pl for k in self.OYUN_KELIME):
                sonuc["oyun_uygulama"].append((p,"Güvenli oyun/uygulama")); continue
            sonuc["dusuk"].append((p,"Bilinmeyen — düşük risk"))
        return sonuc
    def durum(self)->str:
        if not self.var: return "✗ adb.exe yok (platform-tools indir)"
        b,m=self.cihaz_bagli_mi()
        return f"✓ ADB hazır — {m}" if b else f"⚠ ADB var: {m}"
    def indir_kur(self,ilerleme:Callable=None)->Tuple[bool,str]:
        """platform-tools'u resmi Google adresinden indirir, program klasörüne açar.
        Sisteme kurulum yapmaz (PATH'e dokunmaz), sadece klasöre çıkarır."""
        try: kok=os.path.dirname(os.path.abspath(__file__))
        except: kok=os.getcwd()
        import platform as _pf
        sis=_pf.system()
        url={"Windows":"https://dl.google.com/android/repository/platform-tools-latest-windows.zip",
             "Linux":"https://dl.google.com/android/repository/platform-tools-latest-linux.zip",
             "Darwin":"https://dl.google.com/android/repository/platform-tools-latest-darwin.zip"}.get(sis)
        if not url: return False,f"Desteklenmeyen sistem: {sis}"
        zip_yol=os.path.join(kok,"platform-tools.zip")
        try:
            if ilerleme: ilerleme("İndiriliyor (resmi Google sunucusu)...")
            with requests.get(url,stream=True,timeout=120) as r:
                r.raise_for_status()
                with open(zip_yol,"wb") as f:
                    for blok in r.iter_content(65536):
                        if blok: f.write(blok)
            if ilerleme: ilerleme("Arşiv açılıyor...")
            import zipfile
            with zipfile.ZipFile(zip_yol) as z: z.extractall(kok)
            try: os.remove(zip_yol)
            except: pass
            # Linux/Mac'te çalıştırma izni
            if sis!="Windows":
                ap=os.path.join(kok,"platform-tools","adb")
                if os.path.isfile(ap):
                    try: os.chmod(ap,0o755)
                    except: pass
            self.adb=self._adb_bul(); self.var=bool(self.adb)
            if self.var:
                if ilerleme: ilerleme("Tamamlandı ✓")
                return True,"ADB başarıyla indirildi ve hazır"
            return False,"İndirildi ama adb.exe bulunamadı"
        except Exception as e:
            try:
                if os.path.exists(zip_yol): os.remove(zip_yol)
            except: pass
            return False,f"İndirme hatası: {e}"

class AntivirusVT:
    """Antivirüs alt sistemini toplayan kapsayıcı."""
    def __init__(self,bulundu_cb=None):
        self.imza=ImzaVeritabani()
        self.vt=VirusTotalIstemci()
        self.beyaz=BeyazListe()
        self.pe=PEAnaliz()
        self.yara=YaraMotoru()
        self.tarayici=DosyaTarayici(self.imza,self.vt,self.beyaz,self.pe,self.yara)
        self.karantina=Karantina()
        self.bulundu_cb=bulundu_cb
        self.oto_karantina=False  # tespit edileni otomatik karantinaya al
        self.gz=GercekZamanliKoruma(self.tarayici,self._bulundu)
        self.usb=USBIzleyici(self._usb,self._usb_pc)
        self.adb=ADBTelefon()
        self.tehdit_log=TehditLogDB()
        self.bellek=BellekTarayici()
        self.tehditler:List[Tehdit]=[]
        self.son_tarama=None; self.usb_cb=None; self.usb_pc_cb=None
        self.db=sqlite3.connect("gembercore.db",check_same_thread=False)
        self._db_kur()
    def _db_kur(self):
        try:
            self.db.execute("""CREATE TABLE IF NOT EXISTS taramalar(
                id INTEGER PRIMARY KEY AUTOINCREMENT,zaman TEXT,
                hedef TEXT,taranan INTEGER,tehdit INTEGER,sure REAL)""")
            self.db.commit()
        except: pass
    def _bulundu(self,t:Tehdit):
        self.tehditler.append(t)
        try: self.tehdit_log.ekle(t,kaynak="tarama",durum="tespit")
        except: pass
        if self.oto_karantina:
            t.karantina=self.karantina.ekle(t)
        if self.bulundu_cb: self.bulundu_cb(t)
    def _usb(self,d):
        if self.usb_cb: self.usb_cb(d)
    def _usb_pc(self,tip,ad,surucu):
        if self.usb_pc_cb: self.usb_pc_cb(tip,ad,surucu)
    def tarama_kaydet(self,hedef,taranan,tehdit,sure):
        try:
            self.db.execute("INSERT INTO taramalar VALUES(NULL,?,?,?,?,?)",
                (datetime.now().isoformat(),hedef,taranan,tehdit,sure)); self.db.commit()
        except: pass
    def gecmis(self)->list:
        try:
            return self.db.execute(
                "SELECT zaman,hedef,taranan,tehdit,sure FROM taramalar ORDER BY id DESC LIMIT 30").fetchall()
        except: return []

# ════════════════════════════════════════════════════════════════
#  BÖLÜM B — SİBER KORUMA MOTORU (90 KATMAN + GERÇEK AĞ İZLEME)
# ════════════════════════════════════════════════════════════════
@dataclass
class SaldiriOlayi:
    ip:str; tip:str; detay:str
    zaman:datetime=field(default_factory=datetime.now)
    engellendi:bool=False; tehdit_skoru:int=0
    paket_sayisi:int=0; hedef_portlar:list=field(default_factory=list)
    protokol:str="TCP"; ulke:str="?"; sehir:str="?"; isp:str="?"
    ai_analiz:dict=field(default_factory=dict); honeypot:bool=False
    parmak_izi:str=""; tor_vpn:bool=False; tekrar_sayi:int=1
    sahte_ayakizi:dict=field(default_factory=dict); bot_skoru:float=0.0
    gercek:bool=False
    def __post_init__(self):
        if self.tehdit_skoru==0: self.tehdit_skoru=self._skor()
        if not self.parmak_izi:
            self.parmak_izi=hashlib.sha256(f"{self.ip}{self.isp}{self.ulke}".encode()).hexdigest()[:16]
    def _skor(self)->int:
        return {"DDoS":95,"SYN_FLOOD":92,"UDP_FLOOD":88,"ICMP_FLOOD":78,"PORT_TARAMA":72,
            "BRUTE_FORCE":87,"HTTP_FLOOD":80,"SLOWLORIS":75,"ANOMALI":65,"PAYLOAD":85,
            "RATE_LIMIT":55,"BLACKLIST":99,"DNS_TUNEL":88,"ARP_SPOOF":93,"BOTNET":94,
            "TOR_VPN":70,"EXFILTRATION":90,"ZERO_DAY":98,"COK_BAGLANTI":68,"KOTU_IP":90,
            "SUPHELI_PORT":74}.get(self.tip,50)
    def sozluk(self)->dict:
        return {k:(str(v) if isinstance(v,datetime) else v) for k,v in self.__dict__.items()}

class IPTakipci:
    def __init__(self):
        self.paket_zaman=defaultdict(list); self.syn=defaultdict(int)
        self.udp=defaultdict(int); self.icmp=defaultdict(int); self.http=defaultdict(int)
        self.portlar=defaultdict(set); self.istek_zaman=defaultdict(list)
        self.baglanti=defaultdict(int)
        self.engellenen:Set[str]=set(); self.beyaz:Set[str]=set(); self.kara:Set[str]=set()
        self._t=time.time()
    def kaydet(self,ip,port,prot):
        s=time.time(); self.paket_zaman[ip].append(s); self.istek_zaman[ip].append(s)
        if port: self.portlar[ip].add(port)
        m={"SYN":self.syn,"UDP":self.udp,"ICMP":self.icmp,"HTTP":self.http}
        if prot in m: m[prot][ip]+=1
        if s-self._t>60:
            for i in list(self.paket_zaman):
                self.paket_zaman[i]=[t for t in self.paket_zaman[i] if s-t<120]
            self._t=s
    def son_n(self,liste,n):
        s=time.time(); return sum(1 for t in liste if s-t<n)
    def sifirla(self,ip):
        for d in (self.syn,self.udp,self.icmp,self.http): d[ip]=0
        self.portlar[ip].clear()

class KuralMotoru:
    V={"ddos":100,"syn":80,"udp":150,"icmp":50,"http":200,"port":20,"rate":300,"baglanti":80}
    def __init__(self,a=None): self.a={**self.V,**(a or {})}
    def kontrol(self,ip,tk,prot):
        c=[(tk.son_n(tk.paket_zaman[ip],1)>=self.a["ddos"],"DDoS","Saniyede aşırı paket",prot),
           (tk.syn[ip]>=self.a["syn"],"SYN_FLOOD","TCP SYN seli","SYN"),
           (tk.udp[ip]>=self.a["udp"],"UDP_FLOOD","UDP sel","UDP"),
           (tk.icmp[ip]>=self.a["icmp"],"ICMP_FLOOD","ICMP ping seli","ICMP"),
           (tk.http[ip]>=self.a["http"],"HTTP_FLOOD","HTTP istek seli","HTTP"),
           (len(tk.portlar[ip])>=self.a["port"],"PORT_TARAMA",f"{len(tk.portlar[ip])} port tarandı",prot),
           (tk.son_n(tk.istek_zaman[ip],60)>=self.a["rate"],"RATE_LIMIT","İstek limiti aşıldı",prot),
           (tk.baglanti[ip]>=self.a["baglanti"],"COK_BAGLANTI","Anormal çok eşzamanlı bağlantı",prot)]
        for k,tip,d,p in c:
            if k: return (tip,d,p)
        return None

class SanalAyakIzi:
    OS=["Windows Server 2019","Ubuntu 22.04","CentOS 8","FreeBSD 13","Debian 12","Red Hat 9"]
    SRV=[{"port":22,"banner":"SSH-2.0-OpenSSH_8.9"},{"port":80,"banner":"Apache/2.4.56"},
         {"port":443,"banner":"nginx/1.24.0"},{"port":3306,"banner":"MySQL 8.0.33"},
         {"port":21,"banner":"220 vsftpd 3.0.5"},{"port":5432,"banner":"PostgreSQL 15.3"}]
    CVE=["CVE-2023-44487 (sahte)","CVE-2024-3400 (sahte)","CVE-2023-46747 (sahte)"]
    def __init__(self): self.profiller={}
    def profil(self,ip):
        if ip in self.profiller: return self.profiller[ip]
        p={"os":random.choice(self.OS),"hostname":f"srv-{random.randint(100,999)}.internal",
           "portlar":random.sample(self.SRV,random.randint(3,5)),
           "acikliklar":random.sample(self.CVE,random.randint(1,2)),
           "uptime":random.randint(30,400)}
        self.profiller[ip]=p; return p

class TorVPNTespit:
    def __init__(self):
        self.tor:Set[str]=set()
        threading.Thread(target=self._cek,daemon=True).start()
    def _cek(self):
        try:
            r=requests.get("https://check.torproject.org/torbulkexitlist",timeout=10)
            if r.status_code==200:
                self.tor={x.strip() for x in r.text.splitlines() if x.strip()}
                log.info(f"Tor listesi: {len(self.tor)} IP")
        except: pass
    def kontrol(self,ip)->bool: return ip in self.tor

class IPReputation:
    URL="https://raw.githubusercontent.com/stamparm/ipsum/master/levels/3.txt"
    def __init__(self):
        self.kotu:Set[str]=set()
        threading.Thread(target=self._cek,daemon=True).start()
    def _cek(self):
        try:
            r=requests.get(self.URL,timeout=15)
            if r.status_code==200:
                for s in r.text.splitlines():
                    ip=s.strip().split('\t')[0].split('#')[0].strip()
                    if ip and not ip.startswith('#'): self.kotu.add(ip)
                log.info(f"Kara liste: {len(self.kotu)} IP")
        except: pass
    def kotu_mu(self,ip)->bool: return ip in self.kotu

class ParmakIzi:
    def __init__(self):
        self.p=defaultdict(lambda:{"ilk":None,"son":None,"sayi":0,"ipler":set(),"tipler":Counter(),"risk":0})
        self.ip_piz={}
    def kaydet(self,o):
        x=self.p[o.parmak_izi]
        if not x["ilk"]: x["ilk"]=o.zaman
        x["son"]=o.zaman; x["sayi"]+=1; x["ipler"].add(o.ip); x["tipler"][o.tip]+=1
        x["risk"]=min(100,x["sayi"]*5+len(x["ipler"])*10); self.ip_piz[o.ip]=o.parmak_izi
    def al(self,ip):
        piz=self.ip_piz.get(ip); return dict(self.p[piz]) if piz else {}

class GeoIP:
    def __init__(self): self.c={}
    def bul(self,ip):
        if ip in self.c: return self.c[ip]
        if ip.startswith(("192.168.","10.","127.","172.","169.254.","::")):
            return {"ulke":"Yerel","kod":"LAN","sehir":"—","isp":"—"}
        try:
            r=requests.get(f"http://ip-api.com/json/{ip}?fields=country,countryCode,city,isp",timeout=5)
            if r.status_code==200:
                v=r.json(); s={"ulke":v.get("country","?"),"kod":v.get("countryCode","?"),
                    "sehir":v.get("city","?"),"isp":v.get("isp","?")}
                self.c[ip]=s; return s
        except: pass
        return {"ulke":"?","kod":"?","sehir":"?","isp":"?"}

class MLMotoru:
    def __init__(self):
        self.model=IsolationForest(contamination=0.1,random_state=42,n_estimators=100) if ML_VAR else None
        self.scaler=StandardScaler() if ML_VAR else None
        self.tampon=[]; self.egitildi=False
    def ozellik(self,ip,tk):
        return [len(tk.paket_zaman.get(ip,[])),tk.syn.get(ip,0),tk.udp.get(ip,0),
                tk.icmp.get(ip,0),tk.http.get(ip,0),len(tk.portlar.get(ip,set())),
                tk.baglanti.get(ip,0)]
    def ekle(self,ip,tk):
        if not ML_VAR: return
        self.tampon.append(self.ozellik(ip,tk))
        if len(self.tampon)>=80 and not self.egitildi:
            try:
                self.model.fit(self.scaler.fit_transform(np.array(self.tampon)))
                self.egitildi=True; log.info("ML eğitildi")
            except Exception as e: log.warning(f"ML: {e}")
    def anomali(self,ip,tk):
        if not ML_VAR or not self.egitildi: return False
        try: return self.model.predict(self.scaler.transform(np.array([self.ozellik(ip,tk)])))[0]==-1
        except: return False
    def durum(self):
        if not ML_VAR: return "scikit-learn yüklü değil"
        return f"Aktif — {len(self.tampon)} örnek" if self.egitildi else f"Eğitim: {len(self.tampon)}/80"

class AIYonetici:
    """Çoklu AI sağlayıcı + yedekli (failover): Groq, OpenAI, OpenRouter, DeepSeek, Gemini.
    Anahtarlar .env'den okunur. Biri çökerse sıradakine geçer."""
    SIS=("Sen GEMBERCORE V3.0 siber güvenlik AI analistisin. SADECE Türkçe JSON döndür: "
         '{"aciklama":"...","tehdit":"Düşük/Orta/Yüksek/Kritik","savunma":["...","..."],'
         '"amac":"...","saldirgan_profili":"..."}')
    def __init__(self,cb=None):
        self.cb=cb; self.son_hata=""
        self.saglayicilar=[]  # (ad, tur, url, key, model)
        tanim=[
            ("Groq","openai","https://api.groq.com/openai/v1/chat/completions",
             os.getenv("GROQ_API_KEY",""),os.getenv("GROQ_MODEL","llama-3.3-70b-versatile")),
            ("OpenAI","openai","https://api.openai.com/v1/chat/completions",
             os.getenv("OPENAI_API_KEY",""),os.getenv("OPENAI_MODEL","gpt-4o-mini")),
            ("OpenRouter","openai","https://openrouter.ai/api/v1/chat/completions",
             os.getenv("OPENROUTER_API_KEY",""),os.getenv("OPENROUTER_MODEL","openai/gpt-4o-mini")),
            ("DeepSeek","openai","https://api.deepseek.com/v1/chat/completions",
             os.getenv("DEEPSEEK_API_KEY",""),os.getenv("DEEPSEEK_MODEL","deepseek-chat")),
            ("Gemini","gemini","",os.getenv("GEMINI_API_KEY",os.getenv("GOOGLE_API_KEY","")),
             os.getenv("GEMINI_MODEL","gemini-2.0-flash")),
        ]
        # Roller: DeepSeek + Gemini virüs-temizleme odaklı; diğerleri genel siber analiz
        roller={"DeepSeek":"virus","Gemini":"virus","Groq":"genel","OpenAI":"genel","OpenRouter":"genel"}
        for ad,tur,url,key,model in tanim:
            if key: self.saglayicilar.append({"ad":ad,"tur":tur,"url":url,"key":key,"model":model,
                "rol":roller.get(ad,"genel")})
        self.aktif=len(self.saglayicilar)>0
        if not self.aktif: self.son_hata=".env içinde hiçbir API anahtarı bulunamadı"
    def _virus_saglayici(self):
        """Virüs-temizleme odaklı sağlayıcıları öne alır."""
        v=[s for s in self.saglayicilar if s.get("rol")=="virus"]
        return v+[s for s in self.saglayicilar if s.get("rol")!="virus"]
    def virus_analiz(self,tehdit_ad,tip,sebep)->dict:
        """Bir tehdit için temizleme önerisi üretir (virüs-odaklı AI'lar önce)."""
        if not self.aktif: return {"aciklama":sebep,"temizleme":["Karantinaya al"],"kaynak":"kural"}
        sis=("Sen bir antivirüs temizleme uzmanısın. SADECE Türkçe JSON döndür: "
             '{"aciklama":"bu nedir","tehlike":"ne yapar","temizleme":["adım1","adım2"],"guvenli_mi":"evet/hayır"}')
        p=f"Tespit: {tehdit_ad} | Tür: {tip} | Sebep: {sebep}"
        for s in self._virus_saglayici():
            try:
                eski=self.SIS
                ic=self._istek_sis(s,sis,p)
                d=self._coz(ic); d["kaynak"]=s["ad"]; return d
            except Exception as e:
                self.son_hata=f"{s['ad']}: {e}"; continue
        return {"aciklama":sebep,"temizleme":["Karantinaya al","Sistemi tara"],"kaynak":"kural"}
    def _istek_sis(self,s,sistem,prompt,enfazla=400)->str:
        """Özel sistem mesajıyla istek (virüs analizi için)."""
        if s["tur"]=="openai":
            r=requests.post(s["url"],headers={"Authorization":f"Bearer {s['key']}",
                "Content-Type":"application/json"},timeout=25,
                json={"model":s["model"],"temperature":0.2,"max_tokens":enfazla,
                    "messages":[{"role":"system","content":sistem},{"role":"user","content":prompt}]})
            r.raise_for_status(); return r.json()["choices"][0]["message"]["content"]
        else:
            url=f"https://generativelanguage.googleapis.com/v1beta/models/{s['model']}:generateContent?key={s['key']}"
            r=requests.post(url,timeout=25,json={"contents":[{"parts":[{"text":sistem+"\n\n"+prompt}]}],
                "generationConfig":{"temperature":0.2,"maxOutputTokens":enfazla}})
            r.raise_for_status(); return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    def analiz_async(self,o):
        if self.aktif: threading.Thread(target=self._t,args=(o,),daemon=True).start()
    def _t(self,o):
        o.ai_analiz=self._analiz(o)
        if self.cb: self.cb(o)
    def _istek(self,s,prompt,enfazla=400)->str:
        if s["tur"]=="openai":
            r=requests.post(s["url"],headers={"Authorization":f"Bearer {s['key']}",
                "Content-Type":"application/json"},timeout=25,
                json={"model":s["model"],"temperature":0.2,"max_tokens":enfazla,
                    "messages":[{"role":"system","content":self.SIS},{"role":"user","content":prompt}]})
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]
        else:  # gemini
            url=f"https://generativelanguage.googleapis.com/v1beta/models/{s['model']}:generateContent?key={s['key']}"
            r=requests.post(url,timeout=25,json={"contents":[{"parts":[
                {"text":self.SIS+"\n\nVeri:\n"+prompt}]}],
                "generationConfig":{"temperature":0.2,"maxOutputTokens":enfazla}})
            r.raise_for_status()
            return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    def _coz(self,ic)->dict:
        ic=ic.strip()
        if "```json" in ic: ic=ic.split("```json")[1].split("```")[0].strip()
        elif "```" in ic: ic=ic.split("```")[1].split("```")[0].strip()
        return json.loads(ic)
    def _analiz(self,o):
        if not self.aktif: return self._yedek(o)
        p=(f"IP:{o.ip} Tip:{o.tip} Detay:{o.detay} Skor:{o.tehdit_skoru} Ülke:{o.ulke} "
           f"İSP:{o.isp} Tor/VPN:{o.tor_vpn} Parmak:{o.parmak_izi} Gerçek:{o.gercek}")
        for s in self.saglayicilar:  # yedekli: sırayla dene
            try:
                d=self._coz(self._istek(s,p)); d["kaynak"]=s["ad"]; return d
            except Exception as e:
                self.son_hata=f"{s['ad']}: {e}"; log.warning(f"AI {s['ad']}: {e}"); continue
        return self._yedek(o)
    def test(self)->str:
        if not self.aktif: return f"✗ Aktif API yok: {self.son_hata}"
        sonuc=[]
        for s in self.saglayicilar:
            try:
                c=self._istek(s,"Sadece 'OK' yaz.",enfazla=10)
                sonuc.append(f"✓ {s['ad']} ({s['model']}): {c.strip()[:20]}")
            except Exception as e:
                sonuc.append(f"✗ {s['ad']}: {str(e)[:50]}")
        return "\n".join(sonuc)
    def _yedek(self,o):
        sv=("Kritik" if o.tehdit_skoru>=90 else "Yüksek" if o.tehdit_skoru>=75
            else "Orta" if o.tehdit_skoru>=60 else "Düşük")
        return {"aciklama":f"{o.tip} saldırısı tespit edildi.","tehdit":sv,
                "savunma":[f"{o.ip} engelle","Logları incele","İzlemeye devam et"],
                "amac":"Servis kesintisi / yetkisiz erişim","kaynak":"kural"}
    def durum(self):
        if not self.aktif: return f"✗ AI: {self.son_hata}"
        adlar="+".join(s["ad"] for s in self.saglayicilar)
        return f"✓ AI ({len(self.saglayicilar)}): {adlar}"

class SaatlikIstihbarat:
    """Her saat: NVD'den günün gerçek yeni CVE'lerini çeker, AI ile yorumlar,
    güvenlik önerileri üretir. (Zero-day 'kapatma' değil — gerçekçi istihbarat + öneri.)"""
    def __init__(self,ai:AIYonetici,cb=None):
        self.ai=ai; self.cb=cb; self.calisiyor=False
        self.son_cveler=[]; self.son_ozet=""; self.son_zaman=None
    def baslat(self):
        self.calisiyor=True
        threading.Thread(target=self._dongu,daemon=True).start()
    def durdur(self): self.calisiyor=False
    def _dongu(self):
        # İlk çalıştırmada hemen, sonra her saat
        while self.calisiyor:
            self._guncelle()
            for _ in range(360):  # 360 x 10sn = 1 saat
                if not self.calisiyor: return
                time.sleep(10)
    def simdi_calistir(self):
        threading.Thread(target=self._guncelle,daemon=True).start()
    def _guncelle(self):
        cveler=self._cve_cek()
        self.son_cveler=cveler; self.son_zaman=datetime.now()
        ozet=self._ai_yorum(cveler) if cveler else "Yeni kritik CVE bulunamadı."
        self.son_ozet=ozet
        if self.cb: self.cb(cveler,ozet)
    def _cve_cek(self)->list:
        """NVD'den son 24 saatin yüksek puanlı CVE'lerini çeker."""
        try:
            simdi=datetime.utcnow(); bas=simdi-timedelta(days=1)
            r=requests.get("https://services.nvd.nist.gov/rest/json/cves/2.0",
                params={"pubStartDate":bas.strftime("%Y-%m-%dT%H:%M:%S.000"),
                        "pubEndDate":simdi.strftime("%Y-%m-%dT%H:%M:%S.000"),
                        "resultsPerPage":30},timeout=20)
            if r.status_code!=200: return []
            cveler=[]
            for item in r.json().get("vulnerabilities",[]):
                c=item.get("cve",{})
                desc=next((d["value"] for d in c.get("descriptions",[]) if d.get("lang")=="en"),"")
                puan=0.0
                for mk in ["cvssMetricV31","cvssMetricV30","cvssMetricV2"]:
                    ml=c.get("metrics",{}).get(mk,[])
                    if ml: puan=ml[0].get("cvssData",{}).get("baseScore",0.0); break
                if puan>=7.0:  # sadece yüksek/kritik
                    cveler.append({"id":c.get("id",""),"puan":puan,"aciklama":desc[:200],
                        "kritik":puan>=9.0})
            return sorted(cveler,key=lambda x:-x["puan"])[:15]
        except Exception as e:
            log.warning(f"CVE çekme: {e}"); return []
    def _ai_yorum(self,cveler)->str:
        if not self.ai.aktif or not cveler: return f"{len(cveler)} yeni yüksek riskli CVE bulundu."
        liste="\n".join(f"{c['id']} (CVSS {c['puan']}): {c['aciklama'][:80]}" for c in cveler[:8])
        sis=("Sen siber güvenlik istihbarat analistisin. Aşağıdaki günün yeni CVE'lerini "
             "Türkçe, kısa ve anlaşılır özetle. Sıradan kullanıcı ne yapmalı? 3-4 cümle.")
        for s in self.ai.saglayicilar:
            try:
                return self.ai._istek_sis(s,sis,liste,enfazla=300).strip()
            except: continue
        return f"{len(cveler)} yeni yüksek riskli CVE bulundu (AI yorumu alınamadı)."

class Firewall:
    def __init__(self): self.sistem=platform.system(); self.engellenen:Set[str]=set()
    def engelle(self,ip)->bool:
        try:
            if self.sistem=="Windows":
                subprocess.run(["netsh","advfirewall","firewall","add","rule",
                    f"name=GBC_{ip.replace('.','_')}","dir=in","action=block",
                    f"remoteip={ip}"],capture_output=True,timeout=6,check=True)
            elif self.sistem=="Linux":
                subprocess.run(["iptables","-A","INPUT","-s",ip,"-j","DROP"],
                    capture_output=True,timeout=6,check=True)
            elif self.sistem=="Darwin":
                subprocess.run(["pfctl","-t","gbc","-T","add",ip],capture_output=True,timeout=6)
            self.engellenen.add(ip); return True
        except: return False
    def kaldir(self,ip)->bool:
        try:
            if self.sistem=="Windows":
                subprocess.run(["netsh","advfirewall","firewall","delete","rule",
                    f"name=GBC_{ip.replace('.','_')}"],capture_output=True,timeout=6)
            elif self.sistem=="Linux":
                subprocess.run(["iptables","-D","INPUT","-s",ip,"-j","DROP"],capture_output=True,timeout=6)
            self.engellenen.discard(ip); return True
        except: return False
    def hepsini_kaldir(self):
        for ip in list(self.engellenen): self.kaldir(ip)

class Veritabani:
    def __init__(self,yol="gembercore.db"):
        self.c=sqlite3.connect(yol,check_same_thread=False); self._kur()
    def _kur(self):
        self.c.execute("""CREATE TABLE IF NOT EXISTS saldirilar(
            id INTEGER PRIMARY KEY AUTOINCREMENT,ip TEXT,tip TEXT,detay TEXT,zaman TEXT,
            tehdit_skoru INTEGER,engellendi INTEGER,ulke TEXT,parmak_izi TEXT,gercek INTEGER)""")
        self.c.commit()
    def kaydet(self,o):
        try:
            self.c.execute("INSERT INTO saldirilar VALUES(NULL,?,?,?,?,?,?,?,?,?)",
                (o.ip,o.tip,o.detay,o.zaman.isoformat(),o.tehdit_skoru,int(o.engellendi),
                 o.ulke,o.parmak_izi,int(o.gercek))); self.c.commit()
        except: pass
    def ist(self):
        try:
            t=self.c.execute("SELECT COUNT(*) FROM saldirilar").fetchone()[0]
            k=self.c.execute("SELECT COUNT(*) FROM saldirilar WHERE tehdit_skoru>=90").fetchone()[0]
            return {"toplam":t,"kritik":k}
        except: return {"toplam":0,"kritik":0}

class SiberMotor:
    """90 katmanı yöneten ana siber koruma motoru."""
    AYAR={"oto_engel":False,"honeypot":True,"geoip":True,"ml":True,"tor":True,"ayakizi":True,
          "ddos":100,"syn":80,"udp":150,"icmp":50,"http":200,"port":20,"rate":300,"baglanti":80}
    def __init__(self,cb=None,a=None):
        self.a={**self.AYAR,**(a or {})}; self.cb=cb
        self.tk=IPTakipci(); self.kural=KuralMotoru(self.a); self.fw=Firewall()
        self.aktif_savunma=AktifSavunma(self.fw)
        self.ayakizi=SanalAyakIzi(); self.tor=TorVPNTespit(); self.rep=IPReputation()
        self.parmak=ParmakIzi(); self.geoip=GeoIP(); self.ml=MLMotoru()
        self.ai=AIYonetici(); self.db=Veritabani()
        self.gecmis=deque(maxlen=500)
    def degerlendir(self,ip,port=None,prot="TCP",baglanti=0,gercek=False):
        tk=self.tk
        if ip in tk.beyaz: return None
        if ip in tk.engellenen: return None
        tk.kaydet(ip,port,prot)
        if baglanti: tk.baglanti[ip]=baglanti
        if self.rep.kotu_mu(ip): return self._uret(ip,"KOTU_IP","Bilinen kötü IP (kara liste)",prot,gercek)
        if ip in tk.kara: return self._uret(ip,"BLACKLIST","Kara listede",prot,gercek)
        self.ml.ekle(ip,tk)
        if self.a["ml"] and self.ml.anomali(ip,tk):
            return self._uret(ip,"ANOMALI","ML anormal trafik",prot,gercek)
        s=self.kural.kontrol(ip,tk,prot)
        if s: return self._uret(ip,s[0],s[1],s[2],gercek)
        if port and port in {4444,5555,6666,31337,1337,9999,12345}:
            return self._uret(ip,"SUPHELI_PORT",f"Şüpheli C2 portu: {port}",prot,gercek)
        return None
    def _uret(self,ip,tip,detay,prot,gercek):
        o=SaldiriOlayi(ip=ip,tip=tip,detay=detay,protokol=prot,gercek=gercek,
            paket_sayisi=len(self.tk.paket_zaman.get(ip,[])),
            hedef_portlar=list(self.tk.portlar.get(ip,set()))[:10])
        if self.a["geoip"]:
            g=self.geoip.bul(ip); o.ulke=f"{g['ulke']} ({g['kod']})"; o.sehir=g["sehir"]; o.isp=g["isp"]
        if self.a["tor"]: o.tor_vpn=self.tor.kontrol(ip)
        self.parmak.kaydet(o)
        o.bot_skoru=95 if self.rep.kotu_mu(ip) else 40
        if self.a["ayakizi"]: o.sahte_ayakizi=self.ayakizi.profil(ip)
        if self.a["oto_engel"]:
            if self.a["honeypot"] and o.tehdit_skoru<80:
                o.honeypot=True
            elif o.ulke!="Yerel (LAN)":
                o.engellendi=self.fw.engelle(ip)
                self.tk.engellenen.add(ip); self.tk.sifirla(ip)
        # Aktif savunma (IPS): C2/yüksek skorlu tehdidi anında engelle
        if self.aktif_savunma.aktif and o.tehdit_skoru>=85 and not o.engellendi:
            if self.aktif_savunma.tehdit_gelince(ip,tip):
                o.engellendi=True; self.tk.engellenen.add(ip)
        self.db.kaydet(o); self.gecmis.append(o); self.ai.analiz_async(o)
        if self.cb: self.cb(o)
        return o
    def ist(self):
        return {"olay":len(self.gecmis),"engellenen":len(self.fw.engellenen),
                "izlenen":len(self.tk.paket_zaman),"honeypot":sum(1 for o in self.gecmis if o.honeypot),
                "parmak":len(self.parmak.p),"tor":len(self.tor.tor),"kara":len(self.rep.kotu),
                "ayakizi":len(self.ayakizi.profiller),"ml":self.ml.durum(),"ai":self.ai.durum(),
                "db":self.db.ist().get("toplam",0),
                "gercek":sum(1 for o in self.gecmis if o.gercek)}

class GercekAgIzleyici:
    """psutil ile GERÇEK ağ bağlantılarını izler (yönetici gerekmeyebilir)."""
    def __init__(self,motor:SiberMotor,log_cb=None):
        self.motor=motor; self.log_cb=log_cb; self.calisiyor=False; self.hata=""
    def baslat(self):
        self.calisiyor=True
        threading.Thread(target=self._dongu,daemon=True).start()
    def _dongu(self):
        while self.calisiyor:
            try:
                baglantilar=psutil.net_connections(kind="inet")
                uzak=defaultdict(lambda:{"sayi":0,"portlar":set()})
                for c in baglantilar:
                    if c.raddr and c.status in ("ESTABLISHED","SYN_SENT","SYN_RECV"):
                        ip=c.raddr.ip
                        if ip and not ip.startswith(("127.","::1")):
                            uzak[ip]["sayi"]+=1
                            if c.laddr: uzak[ip]["portlar"].add(c.laddr.port)
                for ip,d in uzak.items():
                    port=next(iter(d["portlar"]),0)
                    self.motor.degerlendir(ip,port=port,prot="TCP",baglanti=d["sayi"],gercek=True)
            except psutil.AccessDenied:
                self.hata="Bağlantıları okumak için yönetici gerekebilir"
                if self.log_cb: self.log_cb(self.hata)
            except Exception as e:
                self.hata=str(e)
            time.sleep(2)
    def durdur(self): self.calisiyor=False

class ScapyIzleyici:
    """scapy ile GERÇEK paket yakalama (YÖNETİCİ GEREKİR)."""
    def __init__(self,motor:SiberMotor,log_cb=None):
        self.motor=motor; self.log_cb=log_cb; self.calisiyor=False
    def baslat(self)->bool:
        if not SCAPY_VAR: return False
        self.calisiyor=True
        threading.Thread(target=self._sniff,daemon=True).start()
        return True
    def _sniff(self):
        def isle(pkt):
            if not self.calisiyor: return
            try:
                if IP in pkt:
                    ip=pkt[IP].src; prot="TCP"; port=0
                    if TCP in pkt:
                        prot="SYN" if pkt[TCP].flags==2 else "TCP"; port=pkt[TCP].dport
                    elif UDP in pkt: prot="UDP"; port=pkt[UDP].dport
                    elif ICMP in pkt: prot="ICMP"
                    if not ip.startswith(("127.","192.168.","10.")):
                        self.motor.degerlendir(ip,port=port,prot=prot,gercek=True)
            except: pass
        try: sniff(prn=isle,store=False,stop_filter=lambda x:not self.calisiyor)
        except Exception as e:
            if self.log_cb: self.log_cb(f"Scapy hata: {e}")
    def durdur(self): self.calisiyor=False

class RaporMotoru:
    def __init__(self,siber,av): self.siber=siber; self.av=av
    def json_rapor(self):
        v={"baslik":"GEMBERCORE V3.0 Raporu","zaman":datetime.now().isoformat(),
           "siber_ozet":self.siber.ist(),
           "saldirilar":[o.sozluk() for o in list(self.siber.gecmis)[-200:]],
           "tehditler":[{"ad":t.ad,"tip":t.tip,"seviye":t.seviye,"yol":t.yol,"sebep":t.sebep}
                        for t in self.av.tehditler]}
        d=f"rapor_{int(time.time())}.json"
        with open(d,"w",encoding="utf-8") as f: json.dump(v,f,ensure_ascii=False,indent=2)
        return d
    def txt_rapor(self):
        ist=self.siber.ist()
        s=["═"*64,"  GEMBERCORE V3.0 — GÜVENLİK RAPORU","═"*64,
           f"  Tarih: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}",
           f"  Siber olay: {ist['olay']} | Engellenen: {ist['engellenen']} | Gerçek: {ist['gercek']}",
           f"  Antivirüs tehdit: {len(self.av.tehditler)}","","  SON SALDIRILAR:","─"*64]
        for o in list(self.siber.gecmis)[-40:]:
            g="[G]" if o.gercek else "[S]"
            s.append(f"  {g}[{o.zaman.strftime('%H:%M:%S')}] {o.tip:<13}|{o.ip:<16}|{o.ulke:<12}|Skor:{o.tehdit_skoru}")
        s+=["","  ANTİVİRÜS TEHDİTLERİ:","─"*64]
        for t in self.av.tehditler[-30:]:
            s.append(f"  [{t.seviye:<7}] {t.tip:<20} | {t.ad}")
        s+=["═"*64,"  Yetkili bildirim: siber@egm.gov.tr | abuseipdb.com","═"*64]
        d=f"rapor_{int(time.time())}.txt"
        with open(d,"w",encoding="utf-8") as f: f.write("\n".join(s))
        return d
    def sikayet_dilekcesi(self,ad_soyad="",tc="",iletisim="")->str:
        """Siber suç şikayeti için resmi dilekçe taslağı üretir (kullanıcı imzalayıp
        bizzat resmi kanaldan teslim eder)."""
        ist=self.siber.ist()
        # En çok saldıran kaynakları topla
        sayac=Counter(o.ip for o in self.siber.gecmis)
        ulke=Counter(o.ulke for o in self.siber.gecmis if o.ulke not in ("?","Yerel (LAN)"))
        s=[]
        s.append("CUMHURİYET BAŞSAVCILIĞINA")
        s.append("(veya Siber Suçlarla Mücadele Şube Müdürlüğüne)")
        s.append("")
        s.append(f"ŞİKÂYET EDEN     : {ad_soyad or '............................................'}")
        s.append(f"T.C. KİMLİK NO   : {tc or '............................................'}")
        s.append(f"İLETİŞİM         : {iletisim or '............................................'}")
        s.append(f"TARİH            : {datetime.now().strftime('%d/%m/%Y')}")
        s.append("")
        s.append("KONU: Bilişim sistemime yönelik yetkisiz erişim ve saldırı girişimleri")
        s.append("      hakkında şikâyetimdir.")
        s.append("")
        s.append("AÇIKLAMALAR:")
        s.append("")
        s.append("Kullandığım bilgisayar/ağ sistemine yönelik, GEMBERCORE güvenlik yazılımı")
        s.append("tarafından otomatik olarak tespit edilen saldırı ve yetkisiz erişim")
        s.append("girişimleri aşağıda kayıt altına alınmıştır. Türk Ceza Kanunu'nun bilişim")
        s.append("alanında suçları düzenleyen 243-246. maddeleri kapsamında değerlendirilmek")
        s.append("üzere şikâyetçiyim.")
        s.append("")
        s.append(f"Toplam tespit edilen olay : {ist['olay']}")
        s.append(f"Gerçek (canlı) tespit     : {ist['gercek']}")
        s.append(f"Engellenen kaynak         : {ist['engellenen']}")
        s.append("")
        s.append("EN ÇOK SALDIRI YAPAN KAYNAK IP ADRESLERİ:")
        s.append("-"*60)
        for ip,n in sayac.most_common(15):
            g=self.siber.geoip.bul(ip)
            s.append(f"  {ip:<16} | {n:>3} olay | {g.get('ulke','?')} - {g.get('isp','?')[:28]}")
        s.append("")
        s.append("OLAY KAYITLARI (son 40):")
        s.append("-"*60)
        for o in list(self.siber.gecmis)[-40:]:
            s.append(f"  {o.zaman.strftime('%d.%m.%Y %H:%M:%S')} | {o.tip:<13} | {o.ip:<16} | {o.ulke}")
        s.append("")
        s.append("DELİLLER: GEMBERCORE yazılımının ürettiği JSON ve TXT log dosyaları,")
        s.append("'gembercore.log' ve 'gembercore.db' kayıtları ekte sunulabilir.")
        s.append("")
        s.append("HUKUKİ SEBEPLER : TCK m.243-246 ve ilgili mevzuat.")
        s.append("SONUÇ VE İSTEM  : Yukarıda açıkladığım nedenlerle, saldırı girişimlerinde")
        s.append("bulunan kişi/kişiler hakkında gerekli soruşturmanın başlatılmasını saygıyla")
        s.append("arz ve talep ederim.")
        s.append("")
        s.append(f"{'':>40}Şikâyet Eden")
        s.append(f"{'':>40}(Ad Soyad / İmza)")
        s.append("")
        s.append("="*64)
        s.append("RESMİ BAŞVURU KANALLARI (bu dilekçeyi imzalayıp BİZZAT teslim edin):")
        s.append("  • En yakın Cumhuriyet Başsavcılığı (dilekçe ile)")
        s.append("  • Siber Suçlarla Mücadele Şube Müdürlüğü")
        s.append("  • EGM online ihbar: onlineislemler.egm.gov.tr/sayfalar/ihbar.aspx")
        s.append("  • USOM ihbar: usom.gov.tr/ihbar")
        s.append("  • İletişim: siber@egm.gov.tr | 0 (312) 462 57 00")
        s.append("  NOT: İmzalı dilekçeyi tarayıp e-posta ile GÖNDERMEYİN; elden teslim edin.")
        s.append("="*64)
        d=f"siber_sikayet_dilekcesi_{int(time.time())}.txt"
        with open(d,"w",encoding="utf-8") as f: f.write("\n".join(s))
        return d

# ════════════════════════════════════════════════════════════════
#  BÖLÜM C2 — YENİ MOTORLAR (İşlem, Başlangıç, Ağ, Disk, Skor)
# ════════════════════════════════════════════════════════════════

class IslemIzleyici:
    """Çalışan işlemleri canlı izler, şüphelileri tespit eder."""
    SUPHELI_KONUM=["\\temp\\","\\tmp\\","\\downloads\\","\\appdata\\local\\temp\\",
        "\\users\\public\\","\\programdata\\"]
    BILINEN_TEMIZ={"svchost.exe","csrss.exe","lsass.exe","explorer.exe","dwm.exe",
        "taskhostw.exe","conhost.exe","system","registry","idle","wininit.exe",
        "services.exe","smss.exe","fontdrvhost.exe","spoolsv.exe","searchhost.exe",
        "runtimebroker.exe","sihost.exe","ctfmon.exe","dllhost.exe","winlogon.exe"}
    def __init__(self): self.onceki:Dict[int,dict]={}; self.uyarilar:List[dict]=[]
    def tara(self)->List[dict]:
        sonuc=[]
        try:
            for p in psutil.process_iter(["pid","name","exe","cpu_percent","memory_percent",
                                          "status","create_time","username","cmdline"]):
                try:
                    bilgi=p.info; ad=(bilgi["name"] or "").lower()
                    yol=(bilgi["exe"] or "").lower()
                    cpu=bilgi.get("cpu_percent",0) or 0
                    ram=bilgi.get("memory_percent",0) or 0
                    risk=0; notlar=[]
                    # Şüpheli konum
                    for sk in self.SUPHELI_KONUM:
                        if sk in yol: risk+=25; notlar.append("Geçici klasörden çalışıyor"); break
                    # Yüksek CPU
                    if cpu>80: risk+=20; notlar.append(f"CPU: %{cpu:.0f}")
                    # Yüksek RAM
                    if ram>15: risk+=10; notlar.append(f"RAM: %{ram:.0f}")
                    # Bilinen temiz değilse
                    if ad not in self.BILINEN_TEMIZ and yol and "windows" not in yol:
                        risk+=5
                    # Exe yolu yok (gizli)
                    if not yol and ad not in self.BILINEN_TEMIZ:
                        risk+=15; notlar.append("Dosya yolu yok")
                    seviye="güvenli" if risk<20 else "düşük" if risk<40 else "orta" if risk<60 else "yüksek"
                    sonuc.append({"pid":bilgi["pid"],"ad":bilgi["name"],"yol":bilgi.get("exe","—") or "—",
                        "cpu":cpu,"ram":ram,"risk":risk,"seviye":seviye,
                        "notlar":" | ".join(notlar) if notlar else "Normal"})
                except (psutil.NoSuchProcess,psutil.AccessDenied): continue
        except: pass
        self.uyarilar=[s for s in sonuc if s["risk"]>=40]
        return sorted(sonuc,key=lambda x:-x["risk"])

class BaslangicTarayici:
    """Windows başlangıç programlarını tarar (Registry + Startup klasörü)."""
    REG_YOLLAR=[
        (r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run","Kullanıcı"),
        (r"HKLM\Software\Microsoft\Windows\CurrentVersion\Run","Sistem"),
        (r"HKCU\Software\Microsoft\Windows\CurrentVersion\RunOnce","Kullanıcı (tek seferlik)"),
        (r"HKLM\Software\Microsoft\Windows\CurrentVersion\RunOnce","Sistem (tek seferlik)"),
    ]
    def __init__(self): pass
    def tara(self)->List[dict]:
        sonuc=[]
        if platform.system()!="Windows": return sonuc
        for yol,tur in self.REG_YOLLAR:
            try:
                r=subprocess.run(["reg","query",yol],capture_output=True,text=True,
                    timeout=10,encoding="utf-8",errors="ignore",
                    creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                if r.returncode==0:
                    for satir in r.stdout.splitlines():
                        satir=satir.strip()
                        if "REG_SZ" in satir or "REG_EXPAND_SZ" in satir:
                            parcalar=satir.split("    ")
                            parcalar=[p for p in parcalar if p.strip()]
                            if len(parcalar)>=3:
                                ad=parcalar[0].strip()
                                deger=parcalar[-1].strip()
                                risk=0; notlar=tur
                                dl=deger.lower()
                                for sk in IslemIzleyici.SUPHELI_KONUM:
                                    if sk in dl: risk+=30; notlar+=" | Geçici klasör!"; break
                                if not os.path.exists(deger.split('"')[1] if '"' in deger else deger.split()[0] if deger else ""):
                                    risk+=10
                                sonuc.append({"ad":ad,"deger":deger[:80],"tur":tur,"risk":risk,"notlar":notlar})
            except: continue
        # Startup klasörü
        for klasor in [os.path.join(os.environ.get("APPDATA",""),"Microsoft\\Windows\\Start Menu\\Programs\\Startup"),
                       r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs\Startup"]:
            try:
                if os.path.isdir(klasor):
                    for f in os.listdir(klasor):
                        if f.lower().endswith((".lnk",".bat",".cmd",".vbs",".exe")):
                            sonuc.append({"ad":f,"deger":os.path.join(klasor,f),"tur":"Startup Klasörü","risk":5,"notlar":"Başlangıç klasörü"})
            except: continue
        return sorted(sonuc,key=lambda x:-x["risk"])

class AgTrafikMonitor:
    """Hangi program ne kadar ağ kullanıyor, nereye bağlanıyor."""
    SUPHELI_PORTLAR={4444,5555,6666,31337,1337,9999,12345,6667,6697}
    def __init__(self): self.onceki={}
    def tara(self)->List[dict]:
        sonuc=[]
        islem_bag=defaultdict(lambda:{"baglanti":0,"uzak_ip":set(),"portlar":set(),"ad":"?"})
        try:
            for c in psutil.net_connections(kind="inet"):
                if c.pid and c.raddr:
                    d=islem_bag[c.pid]
                    d["baglanti"]+=1
                    d["uzak_ip"].add(c.raddr.ip)
                    d["portlar"].add(c.raddr.port)
                    try:
                        if d["ad"]=="?": d["ad"]=psutil.Process(c.pid).name()
                    except: pass
        except psutil.AccessDenied:
            return [{"pid":0,"ad":"(Yönetici gerekli)","baglanti":0,"uzak_ip":"—",
                     "portlar":"—","risk":0,"notlar":"Bağlantıları okumak için yönetici olarak çalıştır"}]
        except: pass
        for pid,d in islem_bag.items():
            risk=0; notlar=[]
            if d["baglanti"]>20: risk+=20; notlar.append(f"{d['baglanti']} bağlantı")
            if d["portlar"]&self.SUPHELI_PORTLAR:
                risk+=40; notlar.append(f"Şüpheli port: {d['portlar']&self.SUPHELI_PORTLAR}")
            sonuc.append({"pid":pid,"ad":d["ad"],"baglanti":d["baglanti"],
                "uzak_ip":", ".join(list(d["uzak_ip"])[:3]),"portlar":", ".join(str(p) for p in list(d["portlar"])[:5]),
                "risk":risk,"notlar":" | ".join(notlar) if notlar else "Normal"})
        return sorted(sonuc,key=lambda x:-x["risk"])

class DiskTemizleyici:
    """Geçici dosyalar, tarayıcı önbelleği, çöp kutusu boyutunu bulur ve temizler."""
    def __init__(self): pass
    def analiz(self)->Dict[str,dict]:
        sonuc={}
        ev=os.path.expanduser("~")
        hedefler={
            "Windows Temp":(os.environ.get("TEMP",os.path.join(ev,"AppData\\Local\\Temp")),),
            "Tarayıcı Önbellek":(
                os.path.join(ev,"AppData\\Local\\Google\\Chrome\\User Data\\Default\\Cache"),
                os.path.join(ev,"AppData\\Local\\Microsoft\\Edge\\User Data\\Default\\Cache"),
                os.path.join(ev,"AppData\\Local\\Mozilla\\Firefox\\Profiles"),),
            "Windows Prefetch":(r"C:\Windows\Prefetch",),
            "Geri Dönüşüm Kutusu":(r"C:\$Recycle.Bin",),
            "Küçük Resimler":(os.path.join(ev,"AppData\\Local\\Microsoft\\Windows\\Explorer"),),
        }
        for ad,yollar in hedefler.items():
            toplam=0; dosya_sayisi=0
            for yol in yollar:
                try:
                    if os.path.isdir(yol):
                        for dizin,_,dosyalar in os.walk(yol):
                            for f in dosyalar:
                                try:
                                    tam=os.path.join(dizin,f)
                                    toplam+=os.path.getsize(tam); dosya_sayisi+=1
                                except: continue
                except: continue
            sonuc[ad]={"boyut":toplam,"dosya":dosya_sayisi,
                       "boyut_mb":round(toplam/1024/1024,1),
                       "yollar":yollar}
        return sonuc
    def temizle(self,kategori,yollar)->Tuple[int,int]:
        """Belirtilen kategorideki geçici dosyaları siler. Tuple(silinen_dosya, kazanilan_mb)."""
        silinen=0; kazanilan=0
        for yol in yollar:
            try:
                if os.path.isdir(yol):
                    for dizin,_,dosyalar in os.walk(yol,topdown=False):
                        for f in dosyalar:
                            try:
                                tam=os.path.join(dizin,f)
                                boyut=os.path.getsize(tam)
                                os.remove(tam); silinen+=1; kazanilan+=boyut
                            except: continue
            except: continue
        return silinen,round(kazanilan/1024/1024,1)

class GuvenlikSkoru:
    """Sistemin genel güvenlik durumunu değerlendirir (100 üzerinden puan)."""
    def __init__(self): pass
    def hesapla(self,siber=None,av=None)->dict:
        puan=100; detay=[]
        if platform.system()!="Windows":
            return {"puan":50,"harf":"?","detay":["Windows dışı sistem — sınırlı kontrol"]}
        # 1) Windows Firewall
        try:
            r=subprocess.run(["netsh","advfirewall","show","currentprofile","state"],
                capture_output=True,text=True,timeout=10,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if "OFF" in r.stdout.upper(): puan-=20; detay.append("⚠ Windows Firewall KAPALI")
            else: detay.append("✓ Windows Firewall açık")
        except: puan-=5; detay.append("? Firewall durumu okunamadı")
        # 2) Windows Defender
        try:
            r=subprocess.run(["powershell","-NoProfile","-Command",
                "(Get-MpComputerStatus).RealTimeProtectionEnabled"],
                capture_output=True,text=True,timeout=15,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if "True" in r.stdout: detay.append("✓ Windows Defender aktif")
            elif "False" in r.stdout: puan-=15; detay.append("⚠ Windows Defender KAPALI")
            else: detay.append("? Defender durumu belirsiz")
        except: detay.append("? Defender kontrol edilemedi")
        # 3) Yönetici hesabı kontrolü
        if yonetici_mi(): detay.append("✓ Yönetici yetkisi — tam koruma")
        else: puan-=5; detay.append("⚠ Normal kullanıcı — bazı özellikler sınırlı")
        # 4) GEMBERCORE durumu
        if siber:
            ist=siber.ist()
            if ist.get("gercek",0)>0:
                puan-=10; detay.append(f"⚠ {ist['gercek']} gerçek saldırı tespit edildi")
            if ist.get("engellenen",0)>0: detay.append(f"✓ {ist['engellenen']} saldırı engellendi")
        if av:
            if av.tehditler:
                puan-=15; detay.append(f"⚠ {len(av.tehditler)} dosya tehdidi bulundu")
            if av.gz.aktif: detay.append("✓ Gerçek zamanlı koruma açık")
            else: puan-=5; detay.append("⚠ Gerçek zamanlı koruma kapalı")
        # 5) Windows güncellemeleri
        try:
            r=subprocess.run(["powershell","-NoProfile","-Command",
                "(New-Object -ComObject Microsoft.Update.AutoUpdate).Results.LastInstallationSuccessDate"],
                capture_output=True,text=True,timeout=15,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if r.stdout.strip(): detay.append(f"✓ Son güncelleme: {r.stdout.strip()[:10]}")
            else: puan-=5; detay.append("? Güncelleme tarihi okunamadı")
        except: pass
        # 6) Disk şifreleme (BitLocker)
        try:
            r=subprocess.run(["manage-bde","-status","C:"],capture_output=True,text=True,timeout=10,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if "Fully Encrypted" in r.stdout or "Tam Şifreli" in r.stdout:
                detay.append("✓ BitLocker disk şifreleme aktif")
            else: puan-=5; detay.append("⚠ Disk şifreleme (BitLocker) kapalı")
        except: pass
        puan=max(0,min(100,puan))
        harf="A+" if puan>=95 else "A" if puan>=85 else "B" if puan>=70 else "C" if puan>=55 else "D" if puan>=40 else "F"
        return {"puan":puan,"harf":harf,"detay":detay}

class KoktenTemizlik:
    """Bir virüs bulununca arkasında bıraktığı kalıntıları temizler:
    Registry Run kayıtları, Scheduled Task'lar, Service'ler. Yönetici gerekir."""
    def __init__(self): self.win=platform.system()=="Windows"
    def kalintilari_bul(self,virus_ad)->dict:
        """Virüs adına/yoluna göre olası kalıntıları tarar."""
        sonuc={"registry":[],"gorevler":[],"servisler":[]}
        if not self.win: return sonuc
        ad_kok=os.path.splitext(virus_ad)[0].lower()
        # Registry Run kayıtları
        for hkey in [r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run",
                     r"HKLM\Software\Microsoft\Windows\CurrentVersion\Run"]:
            try:
                r=subprocess.run(["reg","query",hkey],capture_output=True,text=True,timeout=10,
                    encoding="utf-8",errors="ignore",creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                for satir in r.stdout.splitlines():
                    if ad_kok in satir.lower():
                        ad=satir.strip().split("    ")[0].strip()
                        sonuc["registry"].append((hkey,ad))
            except: pass
        # Scheduled Tasks
        try:
            r=subprocess.run(["schtasks","/Query","/FO","CSV","/NH"],capture_output=True,text=True,
                timeout=15,encoding="utf-8",errors="ignore",creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            for satir in r.stdout.splitlines():
                if ad_kok in satir.lower():
                    gorev=satir.split(",")[0].strip('"')
                    if gorev: sonuc["gorevler"].append(gorev)
        except: pass
        # Services
        try:
            r=subprocess.run(["sc","query","type=","service","state=","all"],capture_output=True,
                text=True,timeout=15,encoding="utf-8",errors="ignore",creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            for blok in r.stdout.split("SERVICE_NAME:"):
                if ad_kok in blok.lower():
                    sn=blok.strip().split("\n")[0].strip()
                    if sn: sonuc["servisler"].append(sn)
        except: pass
        return sonuc
    def temizle(self,kalintilar)->dict:
        """Bulunan kalıntıları siler. Yönetici gerekir."""
        sonuc={"registry":0,"gorevler":0,"servisler":0,"hata":[]}
        for hkey,ad in kalintilar.get("registry",[]):
            try:
                r=subprocess.run(["reg","delete",hkey,"/v",ad,"/f"],capture_output=True,timeout=10,
                    creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                if r.returncode==0: sonuc["registry"]+=1
            except Exception as e: sonuc["hata"].append(str(e)[:40])
        for gorev in kalintilar.get("gorevler",[]):
            try:
                r=subprocess.run(["schtasks","/Delete","/TN",gorev,"/F"],capture_output=True,timeout=10,
                    creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                if r.returncode==0: sonuc["gorevler"]+=1
            except: pass
        for servis in kalintilar.get("servisler",[]):
            try:
                subprocess.run(["sc","stop",servis],capture_output=True,timeout=10,
                    creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                r=subprocess.run(["sc","delete",servis],capture_output=True,timeout=10,
                    creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                if r.returncode==0: sonuc["servisler"]+=1
            except: pass
        return sonuc

class AktifSavunma:
    """C2/saldırgan IP'sini görünce anında Windows Firewall'a kara liste ekler (IPS)."""
    def __init__(self,firewall):
        self.fw=firewall; self.aktif=False; self.engellenen:Set[str]=set()
    def tehdit_gelince(self,ip,sebep="")->bool:
        """Saldırgan IP'sini anında engeller."""
        if not self.aktif: return False
        if ip in self.engellenen: return False
        if ip.startswith(("127.","192.168.","10.","172.","169.254.")): return False
        ok=self.fw.engelle(ip)
        if ok: self.engellenen.add(ip)
        return ok

class DavranisAnaliz:
    """Hooking OLMADAN güvenli davranışsal analiz: bir sürecin Registry/dosya/ağ
    davranışını izleyerek şüpheli puanı çıkarır."""
    def __init__(self): self.win=platform.system()=="Windows"; self.izlenen={}
    def surec_degerlendir(self,pid)->dict:
        """Bir sürecin davranışsal risk skorunu hesaplar."""
        risk=0; notlar=[]
        try:
            p=psutil.Process(pid)
            with p.oneshot():
                ad=p.name().lower()
                try: yol=(p.exe() or "").lower()
                except: yol=""
                # 1) Şüpheli konum
                for sk in ["\\temp\\","\\appdata\\local\\temp\\","\\users\\public\\","\\programdata\\"]:
                    if sk in yol: risk+=25; notlar.append("Geçici klasörden çalışıyor"); break
                # 2) Çok sayıda alt süreç (process spawning)
                try:
                    cocuk=len(p.children())
                    if cocuk>5: risk+=15; notlar.append(f"{cocuk} alt süreç oluşturmuş")
                except: pass
                # 3) Ağ bağlantıları
                try:
                    baglanti=p.connections(kind="inet")
                    dis=[c for c in baglanti if c.raddr and not c.raddr.ip.startswith(("127.","192.168.","10."))]
                    if len(dis)>10: risk+=20; notlar.append(f"{len(dis)} dış bağlantı")
                    for c in dis:
                        if c.raddr.port in {4444,5555,6666,31337,1337}:
                            risk+=40; notlar.append(f"C2 portu: {c.raddr.port}"); break
                except: pass
                # 4) Komut satırı analizi
                try:
                    cmd=" ".join(p.cmdline()).lower()
                    for kotu in ["-enc ","frombase64","downloadstring","iex ","-nop -w hidden",
                                 "bypass","hidden","invoke-expression"]:
                        if kotu in cmd: risk+=30; notlar.append(f"Şüpheli komut: {kotu.strip()}"); break
                except: pass
                # 5) İmzasız + sistem dışı
                if yol and "windows" not in yol and ad not in IslemIzleyici.BILINEN_TEMIZ:
                    risk+=5
            seviye="temiz" if risk<25 else "şüpheli" if risk<50 else "tehlikeli"
            return {"pid":pid,"ad":p.name(),"risk":min(100,risk),"seviye":seviye,
                    "notlar":" | ".join(notlar) if notlar else "Normal davranış"}
        except: return {"pid":pid,"risk":0,"seviye":"?","notlar":"Okunamadı"}
    def tum_surecler(self,esik=50)->List[dict]:
        sonuc=[]
        try:
            for p in psutil.process_iter(["pid"]):
                d=self.surec_degerlendir(p.info["pid"])
                if d["risk"]>=esik: sonuc.append(d)
        except: pass
        return sorted(sonuc,key=lambda x:-x["risk"])

class StatikAIAnaliz:
    """Docker yerine: şüpheli dosyayı ÇALIŞTIRMADAN statik analiz + AI yorumu.
    (Gerçek malware'i çalıştırmak risklidir; bu güvenli alternatif.)"""
    def __init__(self,pe,ai): self.pe=pe; self.ai=ai
    def analiz(self,yol)->dict:
        sonuc={"dosya":os.path.basename(yol),"pe":None,"strings":[],"ai":""}
        # PE analizi
        if self.pe and self.pe.var:
            sonuc["pe"]=self.pe.analiz(yol)
        # Şüpheli string'ler
        try:
            with open(yol,"rb") as f: veri=f.read(2*1024*1024)
            ilginc=[b"http://",b"https://",b"cmd.exe",b"powershell",b"CreateProcess",
                    b"RegSetValue",b"VirtualAlloc",b"WriteProcessMemory",b".onion",
                    b"bitcoin",b"wallet",b"ransom",b"encrypt"]
            for i in ilginc:
                if i in veri: sonuc["strings"].append(i.decode(errors="ignore"))
        except: pass
        # AI yorumu
        if self.ai and self.ai.aktif:
            ozet=(f"Dosya: {sonuc['dosya']} | "
                   f"PE skoru: {sonuc['pe']['skor'] if sonuc['pe'] else '?'} | "
                   f"Şüpheli string: {', '.join(sonuc['strings'][:8])}")
            sis=("Sen bir malware analistisin. Bu statik analiz verisine bakarak dosyanın "
                 "tehlikeli olup olmadığını Türkçe 2-3 cümleyle değerlendir.")
            for s in self.ai.saglayicilar:
                try: sonuc["ai"]=self.ai._istek_sis(s,sis,ozet,enfazla=250).strip(); break
                except: continue
        return sonuc

class OyunModu:
    """Oyun çalışırken: gereksiz arka plan işlemlerini kısar, RAM temizler,
    GEMBERCORE'u hafif moda alır (koruma açık ama düşük kaynak). CPU önceliği oyuna."""
    # Bilinen oyun süreçleri / launcher'lar
    OYUN_SURECLERI=["valorant","league of legends","csgo","cs2","dota2","gta5","gtav",
        "fortnite","apex","pubg","overwatch","minecraft","javaw","rust","eldenring",
        "cyberpunk","witcher3","steam","game","fifa","fc24","fc25","r5apex","bf2042",
        "warzone","cod","modernwarfare","rocketleague","valheim","terraria"]
    # Oyun sırasında kısılabilecek gereksiz arka plan süreçleri
    KISILACAK=["onedrive","dropbox","googledrivesync","spotify","slack","teams",
        "skype","cortana","yourphone","gamebar","xboxapp","searchindexer"]
    def __init__(self):
        self.aktif=False; self.eski_oncelikler={}; self.win=platform.system()=="Windows"
    def ram_temizle(self)->float:
        """Çalışan süreçlerin working set'ini boşaltır (Windows). Kazanılan MB döner."""
        if not self.win: return 0.0
        once=psutil.virtual_memory().used
        try:
            import ctypes
            k32=ctypes.windll.kernel32; psapi=ctypes.windll.psapi
            for p in psutil.process_iter(["pid"]):
                try:
                    h=k32.OpenProcess(0x1F0FFF,False,p.info["pid"])
                    if h:
                        ctypes.windll.psapi.EmptyWorkingSet(h)
                        k32.CloseHandle(h)
                except: continue
        except: pass
        sonra=psutil.virtual_memory().used
        return max(0,(once-sonra)/1024/1024)
    def oyun_calisiyor_mu(self)->Optional[str]:
        try:
            for p in psutil.process_iter(["name"]):
                ad=(p.info["name"] or "").lower()
                for o in self.OYUN_SURECLERI:
                    if o in ad and "steam" not in ad: return p.info["name"]
        except: pass
        return None
    def baslat(self)->dict:
        """Oyun modunu açar: arka plan kıs, RAM temizle, öncelik ayarla."""
        sonuc={"kisilan":0,"ram_mb":0,"oyun":None}
        self.aktif=True
        if not self.win: return sonuc
        # 1) Gereksiz süreçleri düşük önceliğe al
        for p in psutil.process_iter(["pid","name"]):
            try:
                ad=(p.info["name"] or "").lower()
                if any(k in ad for k in self.KISILACAK):
                    pr=psutil.Process(p.info["pid"])
                    self.eski_oncelikler[p.info["pid"]]=pr.nice()
                    pr.nice(psutil.IDLE_PRIORITY_CLASS)
                    sonuc["kisilan"]+=1
            except: continue
        # 2) RAM temizle
        sonuc["ram_mb"]=round(self.ram_temizle(),0)
        # 3) Oyuna yüksek öncelik
        oyun=self.oyun_calisiyor_mu(); sonuc["oyun"]=oyun
        if oyun:
            for p in psutil.process_iter(["pid","name"]):
                try:
                    if oyun.lower() in (p.info["name"] or "").lower():
                        psutil.Process(p.info["pid"]).nice(psutil.HIGH_PRIORITY_CLASS)
                except: continue
        return sonuc
    def durdur(self)->bool:
        """Oyun modunu kapatır, eski öncelikleri geri yükler."""
        self.aktif=False
        if not self.win: return True
        for pid,oncelik in self.eski_oncelikler.items():
            try: psutil.Process(pid).nice(oncelik)
            except: continue
        self.eski_oncelikler.clear()
        return True

class OyunModuIzleyici:
    """Oyun açılınca otomatik Oyun Modu'na geçer, kapanınca normale döner."""
    def __init__(self,oyun_modu:OyunModu,cb=None):
        self.om=oyun_modu; self.cb=cb; self.calisiyor=False; self.oyun_acik=False
    def baslat(self):
        self.calisiyor=True
        threading.Thread(target=self._dongu,daemon=True).start()
    def durdur(self): self.calisiyor=False
    def _dongu(self):
        while self.calisiyor:
            time.sleep(8)
            if not self.calisiyor: break
            oyun=self.om.oyun_calisiyor_mu()
            if oyun and not self.oyun_acik:
                self.oyun_acik=True
                sonuc=self.om.baslat()
                if self.cb: self.cb("acildi",oyun,sonuc)
            elif not oyun and self.oyun_acik:
                self.oyun_acik=False
                self.om.durdur()
                if self.cb: self.cb("kapandi",None,{})

class OtoBaslat:
    """Windows başlangıcına yönetici olarak ekler + sistem tepsisine küçültür."""
    GOREV_ADI="GEMBERCORE_V3_Koruma"
    def __init__(self):
        self.sistem=platform.system()
    def kayitli_mi(self)->bool:
        if self.sistem!="Windows": return False
        try:
            r=subprocess.run(["schtasks","/Query","/TN",self.GOREV_ADI],
                capture_output=True,timeout=10,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            return r.returncode==0
        except: return False
    def ekle(self)->Tuple[bool,str]:
        if self.sistem!="Windows": return False,"Sadece Windows'ta çalışır"
        try:
            py=sys.executable
            script=os.path.abspath(__file__) if "__file__" in dir() else os.path.join(os.getcwd(),"gembercore_v3.py")
            r=subprocess.run(["schtasks","/Create","/TN",self.GOREV_ADI,
                "/TR",f'"{py}" "{script}"',"/SC","ONLOGON","/RL","HIGHEST",
                "/F","/DELAY","0000:30"],capture_output=True,text=True,timeout=15,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if r.returncode==0: return True,"Windows başlangıcına eklendi (yönetici olarak)"
            return False,f"schtasks hatası: {r.stderr.strip()[:60]}"
        except Exception as e: return False,str(e)
    def kaldir(self)->Tuple[bool,str]:
        try:
            r=subprocess.run(["schtasks","/Delete","/TN",self.GOREV_ADI,"/F"],
                capture_output=True,timeout=10,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            return r.returncode==0,"Başlangıçtan kaldırıldı"
        except Exception as e: return False,str(e)

# ════════════════════════════════════════════════════════════════
#  BÖLÜM C — AVAST TARZI GUI (İKİ MENÜ: ANTİVİRÜS + SİBER KORUMA)
# ════════════════════════════════════════════════════════════════
class GembercoreGUI:
    def __init__(self):
        self.siber=SiberMotor(cb=self._scb)
        self.av=AntivirusVT(bulundu_cb=self._avb)
        self.av.usb_cb=self._usb_bulundu
        self.av.usb_pc_cb=self._usb_pc_uyari
        self.rapor=RaporMotoru(self.siber,self.av)
        self.islem_iz=IslemIzleyici()
        self.baslangic=BaslangicTarayici()
        self.ag_trafik=AgTrafikMonitor()
        self.disk_temiz=DiskTemizleyici()
        self.guv_skor=GuvenlikSkoru()
        self.oto_baslat=OtoBaslat()
        self.istihbarat=SaatlikIstihbarat(self.siber.ai,cb=self._istihbarat_geldi)
        self.oyun_modu=OyunModu()
        self.oyun_izleyici=OyunModuIzleyici(self.oyun_modu,cb=self._oyun_modu_olay)
        self.kokten=KoktenTemizlik()
        self.davranis=DavranisAnaliz()
        self.statik_ai=StatikAIAnaliz(self.av.pe,self.siber.ai)
        self.tray=None
        self.gercek_ag=GercekAgIzleyici(self.siber,log_cb=self._log_async)
        self.scapy_iz=ScapyIzleyici(self.siber,log_cb=self._log_async)
        self.olaylar=deque(maxlen=500); self.sim_aktif=False; self.bas=0.0
        self.tarama_calisiyor=False; self.tehdit_tree_map={}
        self.aktif_menu="antivirus"

        self.w=ctk.CTk()
        self.w.title("GEMBERCORE V3.0 — Antivirüs & Siber Koruma")
        self.w.geometry("1560x920"); self.w.minsize(1320,780)
        self.w.configure(fg_color=R["bg"])
        self._ust(); self._nav(); self._govde(); self._status()
        self._menu_sec("antivirus")
        self._dongular()
        self.w.protocol("WM_DELETE_WINDOW",self._kapat)
        self.w.mainloop()

    # ── ÜST BAR ──
    def _ust(self):
        b=tk.Frame(self.w,bg=R["koyu"],height=64); b.pack(side="top",fill="x"); b.pack_propagate(False)
        tk.Label(b,text="⬡ GEMBERCORE",font=("Segoe UI",20,"bold"),fg=R["turuncu"],bg=R["koyu"]).pack(side="left",padx=18)
        tk.Label(b,text="V3.0",font=("Segoe UI",11,"bold"),fg=R["soluk"],bg=R["koyu"]).pack(side="left")
        self.kalkan=tk.Label(b,text="●  KORUMA HAZIR",font=("Segoe UI",11,"bold"),fg=R["yesil"],bg=R["koyu"])
        self.kalkan.pack(side="right",padx=18)
        self.saat=tk.Label(b,text="",font=("Consolas",10),fg=R["cyan"],bg=R["koyu"]); self.saat.pack(side="right",padx=10)
        yt="YÖNETİCİ" if yonetici_mi() else "Normal kullanıcı"
        tk.Label(b,text=f"⚙ {yt}",font=("Segoe UI",9),fg=R["amber"] if yonetici_mi() else R["soluk"],
                 bg=R["koyu"]).pack(side="right",padx=10)

    # ── SOL NAV ──
    def _nav(self):
        self.nav=tk.Frame(self.w,bg=R["nav"],width=212); self.nav.pack(side="left",fill="y")
        self.nav.pack_propagate(False)
        self._menu_btns={}
        for key,ad,ikon,renk in [("antivirus","ANTİVİRÜS","🦠",R["yesil"]),
                                 ("siber","SİBER KORUMA","🛡",R["turuncu"]),
                                 ("araclar","ARAÇLAR","🔧",R["cyan"])]:
            f=tk.Frame(self.nav,bg=R["nav"],cursor="hand2")
            f.pack(fill="x",pady=(10,0),padx=8)
            cizgi=tk.Frame(f,bg=R["nav"],width=4); cizgi.pack(side="left",fill="y")
            ic=tk.Frame(f,bg=R["nav"]); ic.pack(side="left",fill="x",expand=True)
            l1=tk.Label(ic,text=f"{ikon}  {ad}",font=("Segoe UI",12,"bold"),
                        fg=R["metin2"],bg=R["nav"],anchor="w",pady=12)
            l1.pack(fill="x",padx=8)
            for wdg in (f,ic,l1):
                wdg.bind("<Button-1>",lambda e,k=key:self._menu_sec(k))
            self._menu_btns[key]=(f,cizgi,l1,renk)
        tk.Frame(self.nav,bg=R["sinir"],height=1).pack(fill="x",pady=10,padx=12)
        self.alt_nav=tk.Frame(self.nav,bg=R["nav"]); self.alt_nav.pack(fill="both",expand=True)
        # alt: ayarlar
        ayar=tk.Label(self.nav,text="⚙  AYARLAR",font=("Segoe UI",10,"bold"),
                      fg=R["soluk"],bg=R["nav"],cursor="hand2",pady=12)
        ayar.pack(side="bottom",fill="x",padx=16)
        ayar.bind("<Button-1>",lambda e:self._menu_sec("ayar"))

    def _menu_sec(self,key):
        self.aktif_menu=key
        for k,(f,cizgi,l1,renk) in self._menu_btns.items():
            sec=(k==key)
            f.configure(bg=R["navsec"] if sec else R["nav"])
            cizgi.configure(bg=renk if sec else R["nav"])
            for w in (f,l1): pass
            l1.configure(bg=R["navsec"] if sec else R["nav"],fg=renk if sec else R["metin2"])
        for v in self.views.values(): v.pack_forget()
        self.views.get(key,self.views["antivirus"]).pack(fill="both",expand=True)

    # ── GÖVDE (içerik) ──
    def _govde(self):
        self.icerik=tk.Frame(self.w,bg=R["bg"]); self.icerik.pack(side="left",fill="both",expand=True)
        self.views={}
        self._view_antivirus(); self._view_siber(); self._view_araclar(); self._view_ayar()

    # ════════ ANTİVİRÜS GÖRÜNÜMÜ ════════
    def _view_antivirus(self):
        v=tk.Frame(self.icerik,bg=R["bg"]); self.views["antivirus"]=v
        # HERO durum paneli
        hero=tk.Frame(v,bg=R["kart"],height=150); hero.pack(fill="x",padx=18,pady=(16,10)); hero.pack_propagate(False)
        self.av_kalkan_ikon=tk.Label(hero,text="🛡",font=("Segoe UI",54),fg=R["yesil"],bg=R["kart"])
        self.av_kalkan_ikon.pack(side="left",padx=(28,16))
        ki=tk.Frame(hero,bg=R["kart"]); ki.pack(side="left",fill="y",pady=28)
        self.av_durum_b=tk.Label(ki,text="KORUMADASINIZ",font=("Segoe UI",22,"bold"),fg=R["yesil"],bg=R["kart"],anchor="w")
        self.av_durum_b.pack(anchor="w")
        self.av_durum_a=tk.Label(ki,text="Tüm güvenlik modülleri çalışıyor.",font=("Segoe UI",11),
                                 fg=R["metin2"],bg=R["kart"],anchor="w")
        self.av_durum_a.pack(anchor="w",pady=(2,0))
        self.smart_btn=ctk.CTkButton(hero,text="⚡ AKILLI TARAMA",font=ctk.CTkFont("Segoe UI",14,"bold"),
            fg_color=R["yesil2"],hover_color=R["yesil"],text_color="#06210f",width=200,height=52,
            corner_radius=10,command=self._akilli_tarama)
        self.smart_btn.pack(side="right",padx=28)
        # Modül kartları
        kf=tk.Frame(v,bg=R["bg"]); kf.pack(fill="x",padx=18)
        self._av_kartlar={}
        kartlar=[("dosya","🔍","Dosya Tarama","Klasör / sürücü tara",self._tam_tarama),
                 ("gz","🛰","Gerçek Zamanlı","Yeni dosyaları anında tara",None),
                 ("karantina","🔒","Karantina","Yakalananları yönet",None),
                 ("usb","🔌","USB / Telefon","Telefon & USB algıla",None),
                 ("eicar","🧪","Test (EICAR)","Tarayıcıyı test et",self._eicar_test)]
        for i,(k,ik,bas,alt,cmd) in enumerate(kartlar):
            kf.grid_columnconfigure(i,weight=1)
            kart=tk.Frame(kf,bg=R["kart"],highlightbackground=R["sinir"],highlightthickness=1,cursor="hand2")
            kart.grid(row=0,column=i,sticky="nsew",padx=5,pady=6,ipady=4)
            tk.Label(kart,text=ik,font=("Segoe UI",22),fg=R["turuncu"],bg=R["kart"]).pack(pady=(10,2))
            tk.Label(kart,text=bas,font=("Segoe UI",11,"bold"),fg=R["metin"],bg=R["kart"]).pack()
            tk.Label(kart,text=alt,font=("Segoe UI",8),fg=R["soluk"],bg=R["kart"]).pack(pady=(0,4))
            if k in ("gz","usb"):
                sw=ctk.CTkSwitch(kart,text="",progress_color=R["yesil2"],button_color=R["metin"],
                    button_hover_color=R["beyaz"],width=40,
                    command=(self._gz_toggle if k=="gz" else self._usb_toggle))
                sw.pack(pady=(0,8)); self._av_kartlar[k]=sw
            else:
                if cmd:
                    for wd in (kart,):
                        wd.bind("<Button-1>",lambda e,c=cmd:c())
                    for ch in kart.winfo_children():
                        ch.bind("<Button-1>",lambda e,c=cmd:c())
        # Tarama paneli
        tp=tk.Frame(v,bg=R["panel"],highlightbackground=R["sinir"],highlightthickness=1)
        tp.pack(fill="x",padx=18,pady=(10,6))
        yol=tk.Frame(tp,bg=R["panel"]); yol.pack(fill="x",padx=12,pady=10)
        tk.Label(yol,text="Hedef:",font=("Segoe UI",10),fg=R["metin2"],bg=R["panel"]).pack(side="left")
        self.hedef_giris=ctk.CTkEntry(yol,font=ctk.CTkFont("Consolas",10),fg_color=R["kart"],
            border_color=R["sinir2"],text_color=R["cyan"],width=520)
        self.hedef_giris.insert(0,os.path.join(os.path.expanduser("~"),"Downloads"))
        self.hedef_giris.pack(side="left",padx=8)
        ctk.CTkButton(yol,text="Gözat",width=70,fg_color=R["kart2"],hover_color=R["sinir2"],
            command=self._gozat).pack(side="left",padx=4)
        ctk.CTkButton(yol,text="▶ Tara",width=80,fg_color=R["turuncu"],hover_color=R["turuncu2"],
            text_color="#1a0c00",command=self._secili_tara).pack(side="left",padx=4)
        ctk.CTkButton(yol,text="■ Dur",width=60,fg_color=R["kirmizi2"],hover_color=R["kirmizi"],
            command=self._tarama_dur).pack(side="left",padx=4)
        self.tarama_bar=ctk.CTkProgressBar(tp,progress_color=R["yesil2"],fg_color=R["kart"],height=8)
        self.tarama_bar.pack(fill="x",padx=12,pady=(0,4)); self.tarama_bar.set(0)
        self.tarama_lbl=tk.Label(tp,text="Hazır.",font=("Consolas",9),fg=R["soluk"],bg=R["panel"],anchor="w")
        self.tarama_lbl.pack(fill="x",padx=12,pady=(0,4))
        ko=tk.Frame(tp,bg=R["panel"]); ko.pack(fill="x",padx=12,pady=(0,8))
        tk.Label(ko,text="Hassasiyet:",font=("Segoe UI",9),fg=R["metin2"],bg=R["panel"]).pack(side="left")
        self.hassasiyet_sec=ctk.CTkOptionMenu(ko,values=["Düşük","Orta","Yüksek"],width=110,
            fg_color=R["kart2"],button_color=R["turuncu"],button_hover_color=R["turuncu2"],
            command=self._hassasiyet_degis)
        self.hassasiyet_sec.set("Orta"); self.hassasiyet_sec.pack(side="left",padx=8)
        tk.Label(ko,text="(Düşük=sadece kesin tehdit · Yüksek=sezgisel dahil)",
                 font=("Segoe UI",8),fg=R["soluk"],bg=R["panel"]).pack(side="left",padx=4)
        self.oto_kar_sw=ctk.CTkSwitch(ko,text="Otomatik karantina",font=ctk.CTkFont("Segoe UI",9),
            progress_color=R["turuncu"],button_color=R["metin"],button_hover_color=R["beyaz"],
            command=self._oto_karantina_toggle)
        self.oto_kar_sw.pack(side="right",padx=4)
        # Sonuç + karantina sekmeleri
        nb=ttk.Notebook(v,style="G.TNotebook"); nb.pack(fill="both",expand=True,padx=18,pady=(4,14))
        self._stil()
        # Tehditler
        f1=tk.Frame(nb,bg=R["bg"]); nb.add(f1,text="  TESPİT EDİLEN TEHDİTLER  ")
        ust=tk.Frame(f1,bg=R["bg"]); ust.pack(fill="x",pady=4)
        ctk.CTkButton(ust,text="🔒 Karantinaya Al",width=140,fg_color=R["turuncu"],
            hover_color=R["turuncu2"],text_color="#1a0c00",command=self._karantinaya_al).pack(side="left",padx=4)
        ctk.CTkButton(ust,text="✓ Beyaz Listeye Ekle (güvenli)",width=210,fg_color=R["yesil2"],
            hover_color=R["yesil"],text_color="#06210f",command=self._beyaz_ekle).pack(side="left",padx=4)
        self.tehdit_tree=ttk.Treeview(f1,columns=("sev","tip","ad","sebep"),show="headings",style="G.Treeview")
        for k,b,g in [("sev","SEVİYE",80),("tip","TÜR",150),("ad","DOSYA",220),("sebep","SEBEP",340)]:
            self.tehdit_tree.heading(k,text=b); self.tehdit_tree.column(k,width=g)
        self.tehdit_tree.pack(fill="both",expand=True,pady=4)
        for t,bg,fg in [("KRİTİK","#2a0d0d",R["kirmizi"]),("YÜKSEK","#2a1a0d",R["turuncu"]),("ORTA","#2a260d",R["sari"])]:
            self.tehdit_tree.tag_configure(t,background=bg,foreground=fg)
        # Karantina
        f2=tk.Frame(nb,bg=R["bg"]); nb.add(f2,text="  KARANTİNA  ")
        ust2=tk.Frame(f2,bg=R["bg"]); ust2.pack(fill="x",pady=4)
        ctk.CTkButton(ust2,text="↩ Geri Yükle",width=120,fg_color=R["mavi"],hover_color=R["cyan"],
            command=self._karantina_geri).pack(side="left",padx=4)
        ctk.CTkButton(ust2,text="🗑 Kalıcı Sil",width=120,fg_color=R["kirmizi2"],hover_color=R["kirmizi"],
            command=self._karantina_sil).pack(side="left",padx=4)
        ctk.CTkButton(ust2,text="🧹 Tümünü Temizle",width=140,fg_color=R["kart2"],hover_color=R["sinir2"],
            command=self._karantina_temizle).pack(side="left",padx=4)
        self.karantina_tree=ttk.Treeview(f2,columns=("ad","tip","zaman"),show="headings",style="G.Treeview")
        for k,b,g in [("ad","DOSYA",260),("tip","TÜR",180),("zaman","ZAMAN",200)]:
            self.karantina_tree.heading(k,text=b); self.karantina_tree.column(k,width=g)
        self.karantina_tree.pack(fill="both",expand=True,pady=4)
        # Beyaz Liste
        f4=tk.Frame(nb,bg=R["bg"]); nb.add(f4,text="  ✓ BEYAZ LİSTE  ")
        ust4=tk.Frame(f4,bg=R["bg"]); ust4.pack(fill="x",pady=4)
        self.beyaz_giris=ctk.CTkEntry(ust4,font=ctk.CTkFont("Consolas",10),fg_color=R["kart"],
            border_color=R["sinir2"],text_color=R["cyan"],width=420,
            placeholder_text=r"örn: d:\oyunlarim   veya   steam")
        self.beyaz_giris.pack(side="left",padx=4)
        ctk.CTkButton(ust4,text="+ Klasör Ekle",width=110,fg_color=R["yesil2"],hover_color=R["yesil"],
            text_color="#06210f",command=self._beyaz_klasor_ekle).pack(side="left",padx=4)
        ctk.CTkButton(ust4,text="Gözat",width=70,fg_color=R["kart2"],hover_color=R["sinir2"],
            command=self._beyaz_gozat).pack(side="left",padx=4)
        self.imza_sw=ctk.CTkSwitch(ust4,text="İmzalı dosyalara güven",font=ctk.CTkFont("Segoe UI",9),
            progress_color=R["yesil2"],button_color=R["metin"],button_hover_color=R["beyaz"],
            command=self._imza_toggle)
        self.imza_sw.pack(side="right",padx=4)
        tk.Label(f4,text="Yerleşik güvenli alanlar: Steam · Riot Games · Epic · GameLoop · BlueStacks · "
                 "Windows sistem · yaygın launcher'lar",font=("Segoe UI",8),fg=R["soluk"],
                 bg=R["bg"],anchor="w",justify="left",wraplength=900).pack(fill="x",padx=4,pady=(2,0))
        self.beyaz_t=scrolledtext.ScrolledText(f4,font=("Consolas",9),bg=R["koyu"],fg=R["yesil"],
            relief="flat",state="disabled")
        self.beyaz_t.pack(fill="both",expand=True,pady=4)
        # Geçmiş
        f3=tk.Frame(nb,bg=R["bg"]); nb.add(f3,text="  TARAMA GEÇMİŞİ  ")
        self.gecmis_t=scrolledtext.ScrolledText(f3,font=("Consolas",9),bg=R["koyu"],fg=R["metin2"],
            relief="flat",state="disabled")
        self.gecmis_t.pack(fill="both",expand=True,pady=4)
        # 📱 TELEFON sekmesi
        f5=tk.Frame(nb,bg=R["bg"]); nb.add(f5,text="  📱 TELEFON  ")
        ust5=tk.Frame(f5,bg=R["bg"]); ust5.pack(fill="x",pady=4)
        ctk.CTkButton(ust5,text="📱 Telefonu Tara",width=150,fg_color=R["turuncu"],
            hover_color=R["turuncu2"],text_color="#1a0c00",command=self._telefon_tara_baslat).pack(side="left",padx=4)
        ctk.CTkButton(ust5,text="📲 Telefona Bildirim Gönder",width=200,fg_color=R["mavi"],
            hover_color=R["cyan"],command=self._telefon_bildirim_test).pack(side="left",padx=4)
        self.adb_kur_btn=ctk.CTkButton(ust5,text="⬇ ADB Kur",width=110,fg_color=R["mor"],
            hover_color=R["pembe"],command=self._adb_kur)
        self.adb_kur_btn.pack(side="left",padx=4)
        self.telefon_durum=tk.Label(ust5,text="",font=("Consolas",9),fg=R["soluk"],bg=R["bg"])
        self.telefon_durum.pack(side="left",padx=10)
        self.telefon_bar=ctk.CTkProgressBar(f5,progress_color=R["turuncu"],fg_color=R["kart"],height=8)
        self.telefon_bar.pack(fill="x",padx=4,pady=(0,2)); self.telefon_bar.set(0)
        # Sayım kartları
        say5=tk.Frame(f5,bg=R["bg"]); say5.pack(fill="x",pady=4)
        self._tel_say={}
        for i,(k,bas,renk) in enumerate([("kritik","🔴 KRİTİK",R["kirmizi"]),
            ("oyun_uygulama","🟢 OYUN / UYGULAMA",R["yesil"]),("dusuk","🟡 DÜŞÜK",R["sari"])]):
            say5.grid_columnconfigure(i,weight=1)
            kk=tk.Frame(say5,bg=R["kart"],highlightbackground=R["sinir"],highlightthickness=1)
            kk.grid(row=0,column=i,sticky="nsew",padx=4,pady=2)
            tk.Label(kk,text=bas,font=("Segoe UI",9,"bold"),fg=renk,bg=R["kart"]).pack(pady=(6,0))
            l=tk.Label(kk,text="0",font=("Segoe UI",18,"bold"),fg=renk,bg=R["kart"]); l.pack(pady=(0,6))
            self._tel_say[k]=l
        self.telefon_tree=ttk.Treeview(f5,columns=("seviye","paket","aciklama"),
            show="headings",style="G.Treeview")
        for k,b,g in [("seviye","SEVİYE",110),("paket","UYGULAMA / PAKET",340),("aciklama","DURUM",280)]:
            self.telefon_tree.heading(k,text=b); self.telefon_tree.column(k,width=g)
        self.telefon_tree.pack(fill="both",expand=True,pady=4)
        for t,bg,fg in [("kritik","#2a0d0d",R["kirmizi"]),("oyun_uygulama","#0d2a14",R["yesil"]),
            ("dusuk","#2a260d",R["sari"])]:
            self.telefon_tree.tag_configure(t,background=bg,foreground=fg)
        tk.Label(f5,text="ADB kurulumu: developer.android.com/tools/releases/platform-tools → "
                 "indir → 'platform-tools' klasörünü programla aynı yere koy. "
                 "Telefonda: Ayarlar→Telefon hakkında→Yapı no'ya 7 kez bas→Geliştirici Seçenekleri→USB hata ayıklama AÇ.",
                 font=("Segoe UI",8),fg=R["soluk"],bg=R["bg"],wraplength=900,justify="left").pack(fill="x",padx=4,pady=(0,4))
        self._karantina_yenile(); self._beyaz_yenile(); self._telefon_durum_guncelle()

    # ════════ SİBER KORUMA GÖRÜNÜMÜ ════════
    def _view_siber(self):
        v=tk.Frame(self.icerik,bg=R["bg"]); self.views["siber"]=v
        # Kontrol çubuğu
        kc=tk.Frame(v,bg=R["panel"],highlightbackground=R["sinir"],highlightthickness=1)
        kc.pack(fill="x",padx=18,pady=(16,8))
        tk.Label(kc,text="🛡 SİBER KORUMA MODLARI",font=("Segoe UI",12,"bold"),
                 fg=R["turuncu"],bg=R["panel"]).pack(anchor="w",padx=12,pady=(8,2))
        sw=tk.Frame(kc,bg=R["panel"]); sw.pack(fill="x",padx=12,pady=(0,10))
        self._sw={}
        for key,et,renk,cmd in [
            ("sim","Simülasyon (test)",R["mor"],self._sim_toggle),
            ("ag","GERÇEK Ağ İzleme (psutil)",R["yesil2"],self._ag_toggle),
            ("scapy","Scapy Paket Yakalama (yönetici)",R["cyan"],self._scapy_toggle),
            ("engel","Otomatik Engelle (GERÇEK firewall)",R["kirmizi"],self._engel_toggle),
            ("ips","Aktif Savunma / IPS (C2 anında engelle)",R["pembe"],self._ips_toggle)]:
            kutu=tk.Frame(sw,bg=R["kart"],highlightbackground=R["sinir"],highlightthickness=1)
            kutu.pack(side="left",padx=4,pady=2,ipadx=6,ipady=2)
            s=ctk.CTkSwitch(kutu,text=et,font=ctk.CTkFont("Segoe UI",10),
                progress_color=renk,button_color=R["metin"],button_hover_color=R["beyaz"],command=cmd)
            s.pack(padx=8,pady=6); self._sw[key]=s
        # İstatistik kartları
        ist=tk.Frame(v,bg=R["bg"]); ist.pack(fill="x",padx=18)
        self._sk={}
        for i,(key,bas,renk) in enumerate([("olay","SALDIRI",R["kirmizi"]),("gercek","GERÇEK",R["yesil"]),
            ("engellenen","ENGELLENEN",R["turuncu"]),("honeypot","HONEYPOT",R["amber"]),
            ("parmak","PARMAK İZİ",R["mor"]),("tor","TOR LİSTE",R["mavi"]),
            ("kara","KARA LİSTE",R["cyan"]),("db","DB KAYIT",R["soluk"])]):
            ist.grid_columnconfigure(i,weight=1)
            k=tk.Frame(ist,bg=R["kart"],highlightbackground=R["sinir"],highlightthickness=1)
            k.grid(row=0,column=i,sticky="nsew",padx=4,pady=6)
            tk.Label(k,text=bas,font=("Segoe UI",7,"bold"),fg=R["soluk"],bg=R["kart"]).pack(pady=(6,0))
            l=tk.Label(k,text="0",font=("Segoe UI",18,"bold"),fg=renk,bg=R["kart"]); l.pack(pady=(0,6))
            self._sk[key]=l
        # Butonlar
        bf=tk.Frame(v,bg=R["bg"]); bf.pack(fill="x",padx=18,pady=6)
        for m,renk,cmd in [("📄 JSON Rapor",R["cyan"],self._jrapor),("📋 TXT Rapor",R["yesil2"],self._trapor),
            ("⚖ Şikayet Dilekçesi",R["amber"],self._sikayet),
            ("🤖 AI Test",R["mor"],self._ai_test),("🚫 Engelleri Kaldır",R["kirmizi"],self._engel_kaldir),
            ("🗑 Log Temizle",R["soluk"],self._log_temizle)]:
            ctk.CTkButton(bf,text=m,font=ctk.CTkFont("Segoe UI",10),fg_color=R["kart2"],
                hover_color=R["sinir2"],text_color=renk,height=30,command=cmd).pack(side="left",padx=3)
        # Sekmeler
        self._stil()
        nb=ttk.Notebook(v,style="G.TNotebook"); nb.pack(fill="both",expand=True,padx=18,pady=(6,14))
        # LOG
        f=tk.Frame(nb,bg=R["bg"]); nb.add(f,text="  ◈ CANLI LOG  ")
        self.log_t=scrolledtext.ScrolledText(f,font=("Consolas",9),bg=R["koyu"],fg=R["yesil"],
            relief="flat",state="disabled",wrap="word")
        self.log_t.pack(fill="both",expand=True,pady=4)
        for t,r in [("ddos",R["kirmizi"]),("port",R["sari"]),("brute",R["pembe"]),("engel",R["turuncu"]),
            ("bilgi",R["cyan"]),("yesil",R["yesil"]),("baslik",R["turuncu"]),("ai",R["amber"]),
            ("uyari",R["sari"]),("tor",R["mavi"]),("ayakizi",R["mor"]),("gercek",R["yesil2"])]:
            self.log_t.tag_config(t,foreground=r)
        # SALDIRI TABLO
        f=tk.Frame(nb,bg=R["bg"]); nb.add(f,text="  ⚡ SALDIRILAR  ")
        self.tablo=ttk.Treeview(f,columns=("zaman","ip","tip","ulke","skor","mod","durum"),
            show="headings",style="G.Treeview")
        for k,b,g in [("zaman","ZAMAN",80),("ip","IP",130),("tip","TÜR",110),("ulke","ÜLKE",120),
            ("skor","SKOR",60),("mod","MOD",60),("durum","DURUM",90)]:
            self.tablo.heading(k,text=b); self.tablo.column(k,width=g)
        self.tablo.pack(fill="both",expand=True,pady=4)
        for t,bg,fg in [("kritik","#2a0d0d",R["kirmizi"]),("yuksek","#2a1a0d",R["turuncu"]),
            ("orta","#2a260d",R["sari"]),("dusuk","#0d2a1a",R["yesil"])]:
            self.tablo.tag_configure(t,background=bg,foreground=fg)
        # GEO
        f=tk.Frame(nb,bg=R["bg"]); nb.add(f,text="  🌍 COĞRAFYA  ")
        self.geo_c=tk.Canvas(f,bg=R["kart"],height=200,highlightbackground=R["sinir"],highlightthickness=1)
        self.geo_c.pack(fill="x",pady=6)
        self.geo_t=scrolledtext.ScrolledText(f,font=("Consolas",9),bg=R["koyu"],fg=R["cyan"],
            relief="flat",state="disabled")
        self.geo_t.pack(fill="both",expand=True,pady=4)
        # AYAK İZİ
        f=tk.Frame(nb,bg=R["bg"]); nb.add(f,text="  👣 SANAL AYAK İZİ  ")
        self.ayakizi_t=scrolledtext.ScrolledText(f,font=("Consolas",9),bg=R["koyu"],fg=R["mor"],
            relief="flat",state="disabled")
        self.ayakizi_t.pack(fill="both",expand=True,pady=4)
        # PARMAK
        f=tk.Frame(nb,bg=R["bg"]); nb.add(f,text="  🔎 PARMAK İZİ  ")
        self.parmak_t=scrolledtext.ScrolledText(f,font=("Consolas",9),bg=R["koyu"],fg=R["yesil2"],
            relief="flat",state="disabled")
        self.parmak_t.pack(fill="both",expand=True,pady=4)
        # AI
        f=tk.Frame(nb,bg=R["bg"]); nb.add(f,text="  🤖 AI ANALİZ  ")
        self.ai_lbl=tk.Label(f,text=self.siber.ai.durum(),font=("Consolas",9),
            fg=R["yesil"] if self.siber.ai.aktif else R["kirmizi"],bg=R["bg"],anchor="w")
        self.ai_lbl.pack(fill="x",pady=(6,2))
        self.ai_t=scrolledtext.ScrolledText(f,font=("Consolas",9),bg=R["koyu"],fg=R["cyan"],
            relief="flat",state="disabled")
        self.ai_t.pack(fill="both",expand=True,pady=4)
        # AĞ
        f=tk.Frame(nb,bg=R["bg"]); nb.add(f,text="  📡 AĞ  ")
        self.ag_t=scrolledtext.ScrolledText(f,font=("Consolas",9),bg=R["koyu"],fg=R["metin2"],
            relief="flat",state="disabled")
        self.ag_t.pack(fill="both",expand=True,pady=6)
        self._ag_bilgi()

    # ════════ ARAÇLAR GÖRÜNÜMÜ ════════
    def _view_araclar(self):
        v=tk.Frame(self.icerik,bg=R["bg"]); self.views["araclar"]=v
        self._stil()
        nb=ttk.Notebook(v,style="G.TNotebook"); nb.pack(fill="both",expand=True,padx=18,pady=14)
        # ── GÜVENLİK SKORU ──
        f1=tk.Frame(nb,bg=R["bg"]); nb.add(f1,text="  🏆 GÜVENLİK SKORU  ")
        self.skor_frame=tk.Frame(f1,bg=R["bg"]); self.skor_frame.pack(fill="both",expand=True,padx=12,pady=12)
        ctk.CTkButton(self.skor_frame,text="🏆 Güvenlik Skorunu Hesapla",font=ctk.CTkFont("Segoe UI",13,"bold"),
            fg_color=R["turuncu"],hover_color=R["turuncu2"],text_color="#1a0c00",height=44,
            command=self._skor_hesapla).pack(anchor="w",pady=(0,12))
        self.skor_lbl=tk.Label(self.skor_frame,text="—",font=("Segoe UI",64,"bold"),fg=R["yesil"],bg=R["bg"])
        self.skor_lbl.pack(pady=(0,4))
        self.skor_harf=tk.Label(self.skor_frame,text="",font=("Segoe UI",18,"bold"),fg=R["metin2"],bg=R["bg"])
        self.skor_harf.pack(pady=(0,12))
        self.skor_detay=scrolledtext.ScrolledText(self.skor_frame,font=("Consolas",10),bg=R["koyu"],
            fg=R["metin2"],relief="flat",state="disabled",height=12)
        self.skor_detay.pack(fill="both",expand=True)
        # ── İŞLEM İZLEYİCİ ──
        f2=tk.Frame(nb,bg=R["bg"]); nb.add(f2,text="  ⚙ İŞLEMLER  ")
        ust2=tk.Frame(f2,bg=R["bg"]); ust2.pack(fill="x",pady=4)
        ctk.CTkButton(ust2,text="🔄 Yenile",width=100,fg_color=R["turuncu"],hover_color=R["turuncu2"],
            text_color="#1a0c00",command=self._islem_yenile).pack(side="left",padx=4)
        self.islem_lbl=tk.Label(ust2,text="",font=("Consolas",9),fg=R["soluk"],bg=R["bg"])
        self.islem_lbl.pack(side="left",padx=10)
        self.islem_tree=ttk.Treeview(f2,columns=("pid","ad","cpu","ram","risk","notlar"),
            show="headings",style="G.Treeview")
        for k,b,g in [("pid","PID",60),("ad","İŞLEM",180),("cpu","CPU%",60),("ram","RAM%",60),
            ("risk","RİSK",60),("notlar","NOTLAR",320)]:
            self.islem_tree.heading(k,text=b); self.islem_tree.column(k,width=g)
        self.islem_tree.pack(fill="both",expand=True,pady=4)
        for t,bg2,fg2 in [("yuksek","#2a0d0d",R["kirmizi"]),("orta","#2a260d",R["sari"]),
            ("dusuk","#1a1a0d",R["metin2"]),("guvenli","#0d2a14",R["soluk"])]:
            self.islem_tree.tag_configure(t,background=bg2,foreground=fg2)
        # ── BAŞLANGIÇ ──
        f3=tk.Frame(nb,bg=R["bg"]); nb.add(f3,text="  🚀 BAŞLANGIÇ  ")
        ust3=tk.Frame(f3,bg=R["bg"]); ust3.pack(fill="x",pady=4)
        ctk.CTkButton(ust3,text="🔍 Başlangıç Programlarını Tara",width=240,fg_color=R["turuncu"],
            hover_color=R["turuncu2"],text_color="#1a0c00",command=self._baslangic_tara).pack(side="left",padx=4)
        self.baslangic_tree=ttk.Treeview(f3,columns=("ad","tur","deger","notlar"),
            show="headings",style="G.Treeview")
        for k,b,g in [("ad","AD",160),("tur","TÜR",140),("deger","DEĞER",340),("notlar","NOT",160)]:
            self.baslangic_tree.heading(k,text=b); self.baslangic_tree.column(k,width=g)
        self.baslangic_tree.pack(fill="both",expand=True,pady=4)
        # ── AĞ TRAFİK ──
        f4=tk.Frame(nb,bg=R["bg"]); nb.add(f4,text="  🌐 AĞ TRAFİK  ")
        ust4=tk.Frame(f4,bg=R["bg"]); ust4.pack(fill="x",pady=4)
        ctk.CTkButton(ust4,text="🔄 Ağ Bağlantılarını Tara",width=200,fg_color=R["turuncu"],
            hover_color=R["turuncu2"],text_color="#1a0c00",command=self._ag_trafik_tara).pack(side="left",padx=4)
        self.ag_trafik_tree=ttk.Treeview(f4,columns=("ad","baglanti","uzak","portlar","notlar"),
            show="headings",style="G.Treeview")
        for k,b,g in [("ad","PROGRAM",160),("baglanti","BAĞ.",60),("uzak","UZAK IP",200),
            ("portlar","PORTLAR",140),("notlar","NOTLAR",200)]:
            self.ag_trafik_tree.heading(k,text=b); self.ag_trafik_tree.column(k,width=g)
        self.ag_trafik_tree.pack(fill="both",expand=True,pady=4)
        # ── DİSK TEMİZLEYİCİ ──
        f5=tk.Frame(nb,bg=R["bg"]); nb.add(f5,text="  🧹 DİSK TEMİZLE  ")
        ust5=tk.Frame(f5,bg=R["bg"]); ust5.pack(fill="x",pady=4)
        ctk.CTkButton(ust5,text="📊 Analiz Et",width=120,fg_color=R["turuncu"],
            hover_color=R["turuncu2"],text_color="#1a0c00",command=self._disk_analiz).pack(side="left",padx=4)
        ctk.CTkButton(ust5,text="🧹 Seçilenleri Temizle",width=180,fg_color=R["kirmizi2"],
            hover_color=R["kirmizi"],command=self._disk_temizle).pack(side="left",padx=4)
        self.disk_toplam_lbl=tk.Label(ust5,text="",font=("Segoe UI",10,"bold"),fg=R["amber"],bg=R["bg"])
        self.disk_toplam_lbl.pack(side="left",padx=10)
        self.disk_tree=ttk.Treeview(f5,columns=("kat","dosya","boyut"),
            show="headings",style="G.Treeview")
        for k,b,g in [("kat","KATEGORİ",240),("dosya","DOSYA SAYISI",120),("boyut","BOYUT (MB)",120)]:
            self.disk_tree.heading(k,text=b); self.disk_tree.column(k,width=g)
        self.disk_tree.pack(fill="both",expand=True,pady=4)
        self._disk_verisi={}
        # ── TEHDİT LOGLARI ──
        f6=tk.Frame(nb,bg=R["bg"]); nb.add(f6,text="  📋 TEHDİT LOGLARI  ")
        ust6=tk.Frame(f6,bg=R["bg"]); ust6.pack(fill="x",pady=4)
        ctk.CTkButton(ust6,text="🔄 Yenile",width=90,fg_color=R["turuncu"],hover_color=R["turuncu2"],
            text_color="#1a0c00",command=self._log_yenile).pack(side="left",padx=4)
        ctk.CTkButton(ust6,text="🤖 Seçili Tehdidi AI ile Açıkla",width=210,fg_color=R["mor"],
            hover_color=R["pembe"],command=self._log_ai_acikla).pack(side="left",padx=4)
        ctk.CTkButton(ust6,text="🗑 Logları Temizle",width=140,fg_color=R["kirmizi2"],
            hover_color=R["kirmizi"],command=self._log_db_temizle).pack(side="left",padx=4)
        self.log_ist_lbl=tk.Label(ust6,text="",font=("Consolas",9),fg=R["soluk"],bg=R["bg"])
        self.log_ist_lbl.pack(side="left",padx=10)
        self.log_tree=ttk.Treeview(f6,columns=("id","zaman","ad","tip","seviye","kaynak","durum"),
            show="headings",style="G.Treeview")
        for k,b,g in [("id","ID",50),("zaman","ZAMAN",140),("ad","AD",180),("tip","TÜR",150),
            ("seviye","SEVİYE",80),("kaynak","KAYNAK",90),("durum","DURUM",90)]:
            self.log_tree.heading(k,text=b); self.log_tree.column(k,width=g)
        self.log_tree.pack(fill="both",expand=True,pady=4)
        for t,bg2,fg2 in [("KRİTİK","#2a0d0d",R["kirmizi"]),("YÜKSEK","#2a1a0d",R["turuncu"]),
            ("ORTA","#2a260d",R["sari"]),("DÜŞÜK","#1a1a0d",R["metin2"])]:
            self.log_tree.tag_configure(t,background=bg2,foreground=fg2)
        self.log_detay=scrolledtext.ScrolledText(f6,font=("Consolas",9),bg=R["koyu"],fg=R["cyan"],
            relief="flat",state="disabled",height=6)
        self.log_detay.pack(fill="x",pady=4)
        self.log_tree.bind("<<TreeviewSelect>>",self._log_secildi)
        # ── RAM TARAMA ──
        f7=tk.Frame(nb,bg=R["bg"]); nb.add(f7,text="  🧠 RAM TARAMA  ")
        ust7=tk.Frame(f7,bg=R["bg"]); ust7.pack(fill="x",pady=4)
        ctk.CTkButton(ust7,text="🧠 Belleği (RAM) Tara",width=170,fg_color=R["turuncu"],
            hover_color=R["turuncu2"],text_color="#1a0c00",command=self._ram_tara).pack(side="left",padx=4)
        self.ram_lbl=tk.Label(ust7,text="Çalışan işlemlerin belleğinde şüpheli imza arar (yönetici gerekir)",
            font=("Consolas",9),fg=R["soluk"],bg=R["bg"])
        self.ram_lbl.pack(side="left",padx=10)
        self.ram_bar=ctk.CTkProgressBar(f7,progress_color=R["turuncu"],fg_color=R["kart"],height=8)
        self.ram_bar.pack(fill="x",padx=4,pady=2); self.ram_bar.set(0)
        self.ram_tree=ttk.Treeview(f7,columns=("pid","ad","risk","imzalar"),
            show="headings",style="G.Treeview")
        for k,b,g in [("pid","PID",70),("ad","İŞLEM",200),("risk","RİSK",70),("imzalar","BULUNAN İMZALAR",400)]:
            self.ram_tree.heading(k,text=b); self.ram_tree.column(k,width=g)
        self.ram_tree.pack(fill="both",expand=True,pady=4)
        self.ram_tree.tag_configure("tehdit",background="#2a0d0d",foreground=R["kirmizi"])
        # ── AI İSTİHBARAT ──
        f8=tk.Frame(nb,bg=R["bg"]); nb.add(f8,text="  🔔 AI İSTİHBARAT  ")
        ust8=tk.Frame(f8,bg=R["bg"]); ust8.pack(fill="x",pady=4)
        self.istihbarat_sw=ctk.CTkSwitch(ust8,text="Saatlik otomatik istihbarat (AI + NVD CVE)",
            font=ctk.CTkFont("Segoe UI",10),progress_color=R["turuncu"],button_color=R["metin"],
            button_hover_color=R["beyaz"],command=self._istihbarat_toggle)
        self.istihbarat_sw.pack(side="left",padx=4)
        ctk.CTkButton(ust8,text="🔄 Şimdi Çalıştır",width=140,fg_color=R["turuncu"],
            hover_color=R["turuncu2"],text_color="#1a0c00",command=self._istihbarat_simdi).pack(side="left",padx=4)
        self.istihbarat_zaman=tk.Label(ust8,text="Henüz çalışmadı",font=("Consolas",9),fg=R["soluk"],bg=R["bg"])
        self.istihbarat_zaman.pack(side="left",padx=10)
        self.istihbarat_ozet=tk.Label(f8,text="",font=("Segoe UI",10),fg=R["amber"],bg=R["bg"],
            wraplength=1000,justify="left",anchor="w")
        self.istihbarat_ozet.pack(fill="x",padx=4,pady=6)
        self.istihbarat_tree=ttk.Treeview(f8,columns=("id","puan","aciklama"),
            show="headings",style="G.Treeview")
        for k,b,g in [("id","CVE",160),("puan","CVSS",70),("aciklama","AÇIKLAMA",700)]:
            self.istihbarat_tree.heading(k,text=b); self.istihbarat_tree.column(k,width=g)
        self.istihbarat_tree.pack(fill="both",expand=True,pady=4)
        self.istihbarat_tree.tag_configure("kritik",background="#2a0d0d",foreground=R["kirmizi"])
        # ── OYUN MODU ──
        f9=tk.Frame(nb,bg=R["bg"]); nb.add(f9,text="  🎮 OYUN MODU  ")
        ic9=tk.Frame(f9,bg=R["bg"]); ic9.pack(fill="both",expand=True,padx=16,pady=16)
        tk.Label(ic9,text="🎮 OYUN MODU",font=("Segoe UI",18,"bold"),fg=R["turuncu"],bg=R["bg"]).pack(anchor="w")
        tk.Label(ic9,text="Oyun çalışırken: gereksiz arka plan uygulamaları kısılır, RAM temizlenir, "
                 "oyuna CPU önceliği verilir. Koruma açık kalır ama hafif modda çalışır.",
                 font=("Segoe UI",10),fg=R["soluk"],bg=R["bg"],wraplength=900,justify="left").pack(anchor="w",pady=(2,14))
        bf9=tk.Frame(ic9,bg=R["bg"]); bf9.pack(fill="x")
        self.oyun_btn=ctk.CTkButton(bf9,text="🎮 Oyun Modunu Aç",font=ctk.CTkFont("Segoe UI",13,"bold"),
            fg_color=R["yesil2"],hover_color=R["yesil"],text_color="#06210f",height=46,width=220,
            command=self._oyun_modu_toggle)
        self.oyun_btn.pack(side="left",padx=(0,8))
        ctk.CTkButton(bf9,text="🧹 Şimdi RAM Temizle",font=ctk.CTkFont("Segoe UI",11),
            fg_color=R["turuncu"],hover_color=R["turuncu2"],text_color="#1a0c00",height=46,width=180,
            command=self._ram_temizle_manuel).pack(side="left",padx=4)
        self.oyun_oto_sw=ctk.CTkSwitch(bf9,text="Oyun açılınca otomatik geç",
            font=ctk.CTkFont("Segoe UI",10),progress_color=R["yesil2"],button_color=R["metin"],
            button_hover_color=R["beyaz"],command=self._oyun_oto_toggle)
        self.oyun_oto_sw.pack(side="left",padx=14)
        self.oyun_durum=tk.Label(ic9,text="● Oyun Modu kapalı",font=("Segoe UI",13,"bold"),
            fg=R["soluk"],bg=R["bg"])
        self.oyun_durum.pack(anchor="w",pady=(16,4))
        # Canlı sistem göstergesi
        gf=tk.Frame(ic9,bg=R["bg"]); gf.pack(fill="x",pady=8)
        self._oyun_kart={}
        for i,(k,bas,renk) in enumerate([("cpu","CPU KULLANIMI",R["cyan"]),
            ("ram","RAM KULLANIMI",R["mor"]),("oyun","ALGILANANANAN OYUN",R["yesil"])]):
            gf.grid_columnconfigure(i,weight=1)
            kk=tk.Frame(gf,bg=R["kart"],highlightbackground=R["sinir"],highlightthickness=1)
            kk.grid(row=0,column=i,sticky="nsew",padx=4,pady=2)
            tk.Label(kk,text=bas,font=("Segoe UI",8,"bold"),fg=R["soluk"],bg=R["kart"]).pack(pady=(8,0))
            l=tk.Label(kk,text="—",font=("Segoe UI",16,"bold"),fg=renk,bg=R["kart"]); l.pack(pady=(0,8))
            self._oyun_kart[k]=l
        self.oyun_log=scrolledtext.ScrolledText(ic9,font=("Consolas",9),bg=R["koyu"],fg=R["yesil"],
            relief="flat",state="disabled",height=8)
        self.oyun_log.pack(fill="both",expand=True,pady=(10,0))
        self._oyun_gosterge_guncelle()

    # ════════ AYARLAR GÖRÜNÜMÜ ════════
    def _view_ayar(self):
        v=tk.Frame(self.icerik,bg=R["bg"]); self.views["ayar"]=v
        ic=tk.Frame(v,bg=R["bg"]); ic.pack(fill="both",expand=True,padx=40,pady=30)
        tk.Label(ic,text="⚙  AYARLAR",font=("Segoe UI",18,"bold"),fg=R["turuncu"],bg=R["bg"]).pack(anchor="w",pady=(0,4))
        tk.Label(ic,text="API anahtarları .env dosyasından okunur. Buradan test edebilirsin.",
                 font=("Segoe UI",10),fg=R["soluk"],bg=R["bg"]).pack(anchor="w",pady=(0,16))
        durumlar=[("AI Sağlayıcılar",self.siber.ai.durum(),self.siber.ai.aktif),
                  ("YARA kuralları",self.av.yara.durum(),self.av.yara.var),
                  ("PE analizi (pefile)",("✓ Aktif" if PE_VAR else "✗ pip install pefile"),PE_VAR),
                  ("VirusTotal",("✓ Bağlı" if self.av.vt.aktif else "✗ VIRUSTOTAL_KEY yok"),self.av.vt.aktif),
                  ("ML (scikit-learn)",("✓ Yüklü" if ML_VAR else "✗ Yüklü değil"),ML_VAR),
                  ("Gerçek zamanlı (watchdog)",("✓ Yüklü" if WATCH_VAR else "✗ Yüklü değil"),WATCH_VAR),
                  ("Paket yakalama (scapy)",("✓ Yüklü" if SCAPY_VAR else "✗ Yüklü değil"),SCAPY_VAR),
                  ("Yönetici yetkisi",("✓ Var" if yonetici_mi() else "✗ Yok (gerçek engelleme için gerekli)"),yonetici_mi())]
        for ad,durum,ok in durumlar:
            k=tk.Frame(ic,bg=R["kart"],highlightbackground=R["sinir"],highlightthickness=1)
            k.pack(fill="x",pady=3)
            tk.Label(k,text=ad,font=("Segoe UI",11,"bold"),fg=R["metin"],bg=R["kart"],
                     width=28,anchor="w").pack(side="left",padx=12,pady=8)
            tk.Label(k,text=durum,font=("Consolas",10),fg=R["yesil"] if ok else R["kirmizi"],
                     bg=R["kart"],wraplength=620,justify="left").pack(side="left",padx=8)
        ctk.CTkButton(ic,text="🤖 Tüm AI Sağlayıcılarını Test Et",font=ctk.CTkFont("Segoe UI",11,"bold"),
            fg_color=R["mor"],hover_color=R["pembe"],height=38,command=self._ai_test).pack(anchor="w",pady=14)
        self.ayar_sonuc=tk.Label(ic,text="",font=("Consolas",10),fg=R["cyan"],bg=R["bg"],
            wraplength=700,justify="left",anchor="w")
        self.ayar_sonuc.pack(anchor="w",pady=6)
        ornek=("# .env dosyası örneği (programla aynı klasöre koy) — hangisi varsa onu yaz:\n"
               "GROQ_API_KEY=gsk_...\n"
               "OPENAI_API_KEY=sk-...\n"
               "OPENROUTER_API_KEY=sk-or-...\n"
               "DEEPSEEK_API_KEY=sk-...\n"
               "GEMINI_API_KEY=AIza...\n"
               "VIRUSTOTAL_KEY=...   (opsiyonel, dosya hash sorgusu)\n"
               "ABUSEIPDB_KEY=...    (opsiyonel)\n"
               "# Birden fazla yazarsan yedekli çalışır: biri çökerse diğerine geçer.")
        tk.Label(ic,text=ornek,font=("Consolas",9),fg=R["soluk"],bg=R["koyu"],
                 justify="left",anchor="w").pack(fill="x",pady=10,ipady=8,ipadx=8)
        # Otomatik başlatma + arka plan
        tk.Frame(ic,bg=R["sinir"],height=1).pack(fill="x",pady=8)
        tk.Label(ic,text="SİSTEM DAVRANIŞI",font=("Segoe UI",12,"bold"),fg=R["turuncu"],bg=R["bg"]).pack(anchor="w")
        ayf=tk.Frame(ic,bg=R["bg"]); ayf.pack(fill="x",pady=6)
        self.otobaslat_sw=ctk.CTkSwitch(ayf,text="Windows açılışında otomatik başlat (yönetici olarak)",
            font=ctk.CTkFont("Segoe UI",10),progress_color=R["turuncu"],button_color=R["metin"],
            button_hover_color=R["beyaz"],command=self._otobaslat_toggle)
        self.otobaslat_sw.pack(anchor="w",pady=2)
        if self.oto_baslat.kayitli_mi(): self.otobaslat_sw.select()
        self.arkaplan_sw=ctk.CTkSwitch(ayf,text="Kapatınca sistem tepsisinde çalış (sağ tık → Göster/Çıkış)",
            font=ctk.CTkFont("Segoe UI",10),progress_color=R["turuncu"],button_color=R["metin"],
            button_hover_color=R["beyaz"])
        self.arkaplan_sw.pack(anchor="w",pady=2)
        self.arkaplan_sw.select()  # varsayılan: arka planda kal

    def _stil(self):
        s=ttk.Style(); s.theme_use("default")
        s.configure("G.TNotebook",background=R["bg"],borderwidth=0,tabmargins=[2,4,0,0])
        s.configure("G.TNotebook.Tab",background=R["panel"],foreground=R["soluk"],
            font=("Segoe UI",9,"bold"),padding=[14,6],borderwidth=0)
        s.map("G.TNotebook.Tab",background=[("selected",R["kart"])],foreground=[("selected",R["turuncu"])])
        s.configure("G.Treeview",background=R["koyu"],foreground=R["metin"],fieldbackground=R["koyu"],
            font=("Consolas",9),rowheight=25,borderwidth=0)
        s.configure("G.Treeview.Heading",background=R["panel"],foreground=R["turuncu"],
            font=("Segoe UI",8,"bold"),relief="flat")
        s.map("G.Treeview",background=[("selected",R["turuncu"])],foreground=[("selected","#1a0c00")])

    # ════════ ALT DURUM ÇUBUĞU ════════
    def _status(self):
        sb=tk.Frame(self.w,bg=R["koyu"],height=30); sb.pack(side="bottom",fill="x"); sb.pack_propagate(False)
        self.status_l=tk.Label(sb,text="  ● Sistem hazır — Antivirüs + Siber Koruma yüklendi",
            font=("Segoe UI",9),fg=R["yesil"],bg=R["koyu"],anchor="w")
        self.status_l.pack(side="left",padx=8)
        self.cpu_l=tk.Label(sb,text="",font=("Consolas",9),fg=R["soluk"],bg=R["koyu"])
        self.cpu_l.pack(side="right",padx=12)
        self._cpu()
    def _cpu(self):
        try:
            self.cpu_l.configure(text=f"CPU {psutil.cpu_percent():.0f}%   RAM {psutil.virtual_memory().percent:.0f}%")
        except: pass
        self.w.after(2000,self._cpu)

    # ════════ CALLBACK & MARSHALLING ════════
    def _scb(self,o):
        try: self.w.after(0,self._s_isle,o)
        except: pass
    def _avb(self,t):
        try: self.w.after(0,self._av_isle,t)
        except: pass
    def _log_async(self,m):
        try: self.w.after(0,self._log,m,"uyari")
        except: pass
    def _usb_bulundu(self,d):
        try: self.w.after(0,self._usb_sor,d)
        except: pass
    def _usb_pc_uyari(self,tip,ad,surucu):
        try: self.w.after(0,self._usb_uyari_goster,tip,ad,surucu)
        except: pass

    # ════════ SİBER OLAY İŞLEME ════════
    def _s_isle(self,o):
        if not hasattr(self,"_gorulen"): self._gorulen=deque(maxlen=600); self._gorulen_s=set(); self._son={}
        ilk=id(o) not in self._gorulen_s
        if ilk:
            anahtar=(o.ip,o.tip); simdi=time.time()
            # _gorulen set'i sonsuz büyümesin: deque ile sınırla
            if len(self._gorulen)>=self._gorulen.maxlen and self._gorulen:
                eski=self._gorulen[0]; self._gorulen_s.discard(eski)
            self._gorulen.append(id(o)); self._gorulen_s.add(id(o))
            if simdi-self._son.get(anahtar,0)<8 and o.gercek:
                pass
            else:
                self._son[anahtar]=simdi
                # _son sözlüğü de sınırla
                if len(self._son)>400:
                    self._son=dict(list(self._son.items())[-200:])
                self.olaylar.append(o)
                rm={"DDoS":"ddos","SYN_FLOOD":"ddos","UDP_FLOOD":"ddos","ICMP_FLOOD":"ddos",
                    "HTTP_FLOOD":"ddos","PORT_TARAMA":"port","BRUTE_FORCE":"brute","ANOMALI":"ai",
                    "TOR_VPN":"tor","BLACKLIST":"ddos","KOTU_IP":"ddos","COK_BAGLANTI":"uyari",
                    "SUPHELI_PORT":"port"}
                etiket="gercek" if o.gercek else rm.get(o.tip,"bilgi")
                g="🌐G" if o.gercek else "🧪S"
                self._log(f"[{o.zaman.strftime('%H:%M:%S')}] {g} ⚠ {o.tip:<12}| {o.ip:<16}| "
                          f"{o.ulke:<13}| Skor:{o.tehdit_skoru:3d}| {o.detay[:32]}",etiket)
                if o.tor_vpn: self._log(f"   ↳ 🧅 Tor/VPN çıkışı: {o.ip}","tor")
                if o.honeypot: self._log(f"   ↳ 🍯 Honeypot'a yönlendirildi","ai")
                elif o.engellendi: self._log(f"   ↳ 🔒 Firewall ile ENGELLENDİ: {o.ip}","engel")
                if o.sahte_ayakizi:
                    self._log(f"   ↳ 👣 Sahte kimlik: {o.sahte_ayakizi.get('os','?')}","ayakizi")
                    self._ayakizi_log(o)
                self._parmak_log(o)
                tag=("kritik" if o.tehdit_skoru>=90 else "yuksek" if o.tehdit_skoru>=75
                     else "orta" if o.tehdit_skoru>=60 else "dusuk")
                self.tablo.insert("",0,values=(o.zaman.strftime("%H:%M:%S"),o.ip,o.tip,o.ulke,
                    o.tehdit_skoru,"🌐" if o.gercek else "🧪",
                    "🍯" if o.honeypot else "🔒" if o.engellendi else "⚠"),tags=(tag,))
                # Tablo satırlarını sınırla (RAM)
                cocuklar=self.tablo.get_children()
                if len(cocuklar)>300:
                    for eski in cocuklar[300:]: self.tablo.delete(eski)
                self._ist_guncelle(); self._geo_guncelle()
        if o.ai_analiz: self._ai_log(o)

    def _av_isle(self,t:Tehdit):
        iid=self.tehdit_tree.insert("",0,values=(t.seviye,t.tip,t.ad,t.sebep[:60]),tags=(t.seviye,))
        self.tehdit_tree_map[iid]=t
        self.av_durum_b.configure(text="TEHDİT BULUNDU",fg=R["kirmizi"])
        self.av_durum_a.configure(text=f"{len(self.av.tehditler)} tehdit tespit edildi — karantinaya almanız önerilir.")
        self.av_kalkan_ikon.configure(text="⚠",fg=R["kirmizi"])
        self.kalkan.configure(text="●  TEHDİT VAR",fg=R["kirmizi"])
        self._log(f"[AV] Tehdit: {t.ad} — {t.tip} ({t.seviye})","ddos")

    # ════════ ANTİVİRÜS: TARAMA ════════
    def _gozat(self):
        d=filedialog.askdirectory(title="Taranacak klasörü seç")
        if d:
            self.hedef_giris.delete(0,"end"); self.hedef_giris.insert(0,d)
    def _akilli_tarama(self):
        ev=os.path.expanduser("~")
        hedefler=[os.path.join(ev,"Downloads"),os.path.join(ev,"Desktop")]
        tmp=os.environ.get("TEMP") or "/tmp"
        if os.path.isdir(tmp): hedefler.append(tmp)
        self._tarama_baslat([h for h in hedefler if os.path.isdir(h)],"Akıllı Tarama")
    def _tam_tarama(self):
        d=filedialog.askdirectory(title="Tam tarama için klasör/sürücü seç")
        if d: self._tarama_baslat([d],"Tam Tarama")
    def _secili_tara(self):
        y=self.hedef_giris.get().strip()
        if y and os.path.exists(y): self._tarama_baslat([y],"Klasör Tarama")
        else: messagebox.showwarning("GEMBERCORE","Geçerli bir klasör/dosya yolu gir.")
    def _eicar_test(self):
        try:
            klas=os.path.join(os.getcwd(),"eicar_test"); os.makedirs(klas,exist_ok=True)
            with open(os.path.join(klas,"test_virus.txt"),"w") as f: f.write(EICAR)
            self._log("[AV] EICAR test dosyası oluşturuldu, taranıyor...","uyari")
            self._tarama_baslat([klas],"EICAR Testi")
        except Exception as e:
            messagebox.showerror("GEMBERCORE",f"Test oluşturulamadı: {e}")
    def _tarama_dur(self):
        self.av.tarayici.dur=True; self.tarama_lbl.configure(text="Durduruluyor...")
    def _tarama_baslat(self,hedefler,ad):
        if self.tarama_calisiyor: return
        if not hedefler: messagebox.showinfo("GEMBERCORE","Taranacak geçerli hedef yok."); return
        self.tarama_calisiyor=True; self.av.tarayici.dur=False
        self.smart_btn.configure(state="disabled")
        try: self.tarama_bar.configure(mode="indeterminate"); self.tarama_bar.start()
        except: pass
        threading.Thread(target=self._tarama_worker,args=(hedefler,ad),daemon=True).start()
    def _tarama_worker(self,hedefler,ad):
        bas=time.time(); taranan=0; tehdit=0
        for h in hedefler:
            if self.av.tarayici.dur: break
            if os.path.isfile(h):
                self.w.after(0,self._tarama_ilerleme,1,h)
                t=self.av.tarayici.dosya_tara(h)
                if t: self.av._bulundu(t); tehdit+=1
                taranan+=1
            else:
                self.av.tarayici.klasor_tara(h,
                    ilerleme=lambda n,y:self.w.after(0,self._tarama_ilerleme,n,y),
                    bulundu=lambda t:self.av._bulundu(t))
                taranan+=self.av.tarayici.taranan; tehdit+=self.av.tarayici.tehdit_sayisi
        sure=time.time()-bas
        self.av.tarama_kaydet(ad,taranan,tehdit,sure)
        self.w.after(0,self._tarama_bitti,ad,taranan,tehdit,sure)
    def _tarama_ilerleme(self,n,yol):
        self.tarama_lbl.configure(text=f"Taranan: {n}  ·  {os.path.basename(yol)[:60]}")
    def _tarama_bitti(self,ad,taranan,tehdit,sure):
        self.tarama_calisiyor=False; self.smart_btn.configure(state="normal")
        try: self.tarama_bar.stop(); self.tarama_bar.configure(mode="determinate"); self.tarama_bar.set(1)
        except: pass
        self.tarama_lbl.configure(text=f"✓ {ad} tamamlandı — {taranan} dosya, {tehdit} tehdit, {sure:.1f}sn")
        self._log(f"[AV] {ad}: {taranan} dosya tarandı, {tehdit} tehdit bulundu ({sure:.1f}sn)","yesil")
        if tehdit==0:
            self.av_durum_b.configure(text="KORUMADASINIZ",fg=R["yesil"])
            self.av_durum_a.configure(text=f"Son tarama temiz — {taranan} dosya kontrol edildi.")
            self.av_kalkan_ikon.configure(text="🛡",fg=R["yesil"])
            self.kalkan.configure(text="●  KORUMA HAZIR",fg=R["yesil"])
        self._gecmis_yenile()

    # ════════ ANTİVİRÜS: KARANTİNA ════════
    def _karantinaya_al(self):
        sec=self.tehdit_tree.selection()
        if not sec: messagebox.showinfo("GEMBERCORE","Önce tehdit seç."); return
        if not messagebox.askyesno("GEMBERCORE",f"{len(sec)} dosya karantinaya alınsın mı?\n"
            "Dosya etkisizleştirilip veritabanına taşınır (geri alınabilir)."): return
        alinan=[]
        for iid in sec:
            t=self.tehdit_tree_map.get(iid)
            if t and self.av.karantina.ekle(t):
                self.tehdit_tree.delete(iid); self.tehdit_tree_map.pop(iid,None)
                self._log(f"[AV] Karantinaya alındı: {t.ad}","engel")
                alinan.append(t)
        self._karantina_yenile()
        # Kökten temizlik teklifi
        if alinan and messagebox.askyesno("GEMBERCORE — Kökten Temizlik",
            "Virüs karantinaya alındı. Arkasında bıraktığı kalıntıları "
            "(Registry, Zamanlanmış Görev, Servis) da temizleyeyim mi?\n\n"
            "(Yönetici yetkisi gerekir.)"):
            self._kokten_temizle(alinan)
    def _kokten_temizle(self,tehditler):
        self._log("[🧹] Kökten temizlik başladı...","ai")
        def t():
            top={"registry":0,"gorevler":0,"servisler":0}
            for teh in tehditler:
                kal=self.kokten.kalintilari_bul(teh.ad)
                snc=self.kokten.temizle(kal)
                for k in top: top[k]+=snc.get(k,0)
            self.w.after(0,lambda:(
                self._log(f"[🧹] Kökten temizlik: {top['registry']} registry, "
                          f"{top['gorevler']} görev, {top['servisler']} servis temizlendi","yesil"),
                messagebox.showinfo("GEMBERCORE",
                    f"Kökten temizlik tamamlandı:\n"
                    f"• {top['registry']} Registry kaydı\n"
                    f"• {top['gorevler']} Zamanlanmış Görev\n"
                    f"• {top['servisler']} Servis\nsilindi.")))
        threading.Thread(target=t,daemon=True).start()
    def _karantina_yenile(self):
        for i in self.karantina_tree.get_children(): self.karantina_tree.delete(i)
        for kid,o in self.av.karantina.ogeler.items():
            self.karantina_tree.insert("",0,iid=kid,values=(o["ad"],o["tip"],o["zaman"][:19]))
    def _karantina_geri(self):
        sec=self.karantina_tree.selection()
        if not sec: return
        for kid in sec:
            if self.av.karantina.geri_yukle(kid): self._log(f"[AV] Geri yüklendi: {kid}","bilgi")
        self._karantina_yenile()
    def _karantina_sil(self):
        sec=self.karantina_tree.selection()
        if not sec: return
        if not messagebox.askyesno("GEMBERCORE","Seçili dosyalar KALICI silinsin mi? Bu geri alınamaz."): return
        for kid in sec:
            if self.av.karantina.sil(kid): self._log(f"[AV] Kalıcı silindi: {kid}","ddos")
        self._karantina_yenile()
    def _karantina_temizle(self):
        if not self.av.karantina.ogeler: return
        if not messagebox.askyesno("GEMBERCORE","Karantinadaki TÜM dosyalar kalıcı silinsin mi?"): return
        n=self.av.karantina.tumunu_temizle()
        self._log(f"[AV] Karantina temizlendi: {n} dosya silindi","ddos"); self._karantina_yenile()

    # ════════ ANTİVİRÜS: HASSASİYET / OTO-KARANTİNA ════════
    def _hassasiyet_degis(self,deger):
        m={"Düşük":"dusuk","Orta":"orta","Yüksek":"yuksek"}
        self.av.tarayici.hassasiyet=m.get(deger,"orta")
        self._log(f"[AV] Tarama hassasiyeti: {deger}","bilgi")
    def _oto_karantina_toggle(self):
        self.av.oto_karantina=bool(self.oto_kar_sw.get())
        self._log(f"[AV] Otomatik karantina: {'AÇIK' if self.av.oto_karantina else 'kapalı'}",
                  "engel" if self.av.oto_karantina else "uyari")

    # ════════ ANTİVİRÜS: BEYAZ LİSTE ════════
    def _beyaz_ekle(self):
        sec=self.tehdit_tree.selection()
        if not sec: messagebox.showinfo("GEMBERCORE","Güvenli işaretlemek için bir tehdit seç."); return
        for iid in sec:
            t=self.tehdit_tree_map.get(iid)
            if t:
                self.av.beyaz.ekle_yol(os.path.dirname(t.yol).lower())
                if t.hash: self.av.beyaz.ekle_hash(t.hash)
                self.tehdit_tree.delete(iid); self.tehdit_tree_map.pop(iid,None)
                if t in self.av.tehditler: self.av.tehditler.remove(t)
                self._log(f"[AV] Beyaz listeye eklendi (güvenli): {t.ad}","yesil")
        self._beyaz_yenile()
    def _beyaz_klasor_ekle(self):
        y=self.beyaz_giris.get().strip()
        if y:
            self.av.beyaz.ekle_yol(y.lower()); self.beyaz_giris.delete(0,"end")
            self._log(f"[AV] Beyaz listeye eklendi: {y}","yesil"); self._beyaz_yenile()
    def _beyaz_gozat(self):
        d=filedialog.askdirectory(title="Güvenli klasör seç")
        if d:
            self.beyaz_giris.delete(0,"end"); self.beyaz_giris.insert(0,d)
    def _imza_toggle(self):
        self.av.beyaz.imza_kontrol=bool(self.imza_sw.get()); self.av.beyaz.kaydet()
        self._log(f"[AV] İmzalı dosyalara güven: {'AÇIK' if self.av.beyaz.imza_kontrol else 'kapalı'}","bilgi")
    def _beyaz_yenile(self):
        self.beyaz_t.configure(state="normal"); self.beyaz_t.delete("1.0","end")
        self.beyaz_t.insert("end","YERLEŞİK GÜVENLİ ALANLAR (otomatik):\n")
        for p in BeyazListe.GUVENLI_YOLLAR:
            self.beyaz_t.insert("end",f"   ✓ {p}\n")
        self.beyaz_t.insert("end","\nSENİN EKLEDİKLERİN:\n")
        if self.av.beyaz.kullanici_yollari:
            for p in self.av.beyaz.kullanici_yollari: self.beyaz_t.insert("end",f"   ✓ {p}\n")
        else: self.beyaz_t.insert("end","   (henüz yok)\n")
        if self.av.beyaz.kullanici_hashler:
            self.beyaz_t.insert("end",f"\nGÜVENLİ HASH: {len(self.av.beyaz.kullanici_hashler)} adet\n")
        self.beyaz_t.configure(state="disabled")
    def _gecmis_yenile(self):
        self.gecmis_t.configure(state="normal"); self.gecmis_t.delete("1.0","end")
        self.gecmis_t.insert("end",f"{'ZAMAN':<20}{'HEDEF':<22}{'DOSYA':>8}{'TEHDİT':>8}{'SÜRE':>8}\n")
        self.gecmis_t.insert("end","─"*70+"\n")
        for z,h,ta,te,su in self.av.gecmis():
            self.gecmis_t.insert("end",f"{z[:19]:<20}{h[:20]:<22}{ta:>8}{te:>8}{su:>7.1f}s\n")
        self.gecmis_t.configure(state="disabled")
    def _telefon_tara_sor(self,ad):
        if messagebox.askyesno("GEMBERCORE — 📱 Telefon Tarama",
            f"{ad} bağlı ve hazır.\n\nTelefonu şimdi taramak ister misin?\n"
            "(Uygulamalar kritik / oyun-uygulama / düşük diye sıralanır.)"):
            self._menu_sec("antivirus")
            self._telefon_tara_baslat()
    def _telefon_durum_guncelle(self):
        if hasattr(self,"telefon_durum"):
            self.telefon_durum.configure(text=self.av.adb.durum())
    def _adb_kur(self):
        if self.av.adb.var:
            messagebox.showinfo("GEMBERCORE","ADB zaten kurulu ve hazır. ✓"); return
        if not messagebox.askyesno("GEMBERCORE — ADB Kur",
            "Android platform-tools (ADB) resmi Google sunucusundan indirilip\n"
            "program klasörüne açılacak (~15 MB).\n\n"
            "• Sisteme kurulum yapılmaz, sadece bu klasöre iner.\n"
            "• Yönetici gerekmez.\n\nDevam edilsin mi?"): return
        self.adb_kur_btn.configure(state="disabled",text="İndiriliyor...")
        self._log("[📱] ADB indiriliyor (resmi Google sunucusu)...","ai")
        def t():
            ok,mesaj=self.av.adb.indir_kur(
                ilerleme=lambda m:self.w.after(0,lambda:(self._log(f"   ↳ {m}","bilgi"),
                    self.telefon_durum.configure(text=m))))
            def bitir():
                self.adb_kur_btn.configure(state="normal",text="⬇ ADB Kur")
                if ok:
                    self._log(f"[📱] {mesaj} ✓","yesil")
                    self._telefon_durum_guncelle()
                    messagebox.showinfo("GEMBERCORE — ADB",
                        f"{mesaj}\n\nŞimdi telefonda 'USB hata ayıklama'yı açıp\n"
                        "'Telefonu Tara' diyebilirsin.")
                else:
                    self._log(f"[📱] ADB kurulamadı: {mesaj}","ddos")
                    messagebox.showerror("GEMBERCORE — ADB",
                        f"İndirme başarısız:\n{mesaj}\n\n"
                        "İnternet bağlantını kontrol et ya da elle kur:\n"
                        "developer.android.com/tools/releases/platform-tools")
            self.w.after(0,bitir)
        threading.Thread(target=t,daemon=True).start()
    def _telefon_bildirim_test(self):
        if not self.av.adb.var:
            messagebox.showwarning("GEMBERCORE","adb.exe bulunamadı. Bu sekmenin altındaki kurulum adımlarını izle.")
            return
        def t():
            bagli,mesaj=self.av.adb.cihaz_bagli_mi()
            if not bagli:
                self.w.after(0,lambda:messagebox.showwarning("GEMBERCORE",f"Telefon hazır değil:\n{mesaj}")); return
            ok=self.av.adb.bildirim_gonder("🛡 GEMBERCORE","Bu bir test bildirimidir. Koruma aktif.")
            self.w.after(0,lambda:self._log(f"[📱] Test bildirimi {'gönderildi ✓' if ok else 'gönderilemedi (telefon sürümü desteklemiyor olabilir)'}","ai"))
        threading.Thread(target=t,daemon=True).start()
    def _telefon_tara_baslat(self):
        self._telefon_durum_guncelle()
        if not self.av.adb.var:
            messagebox.showwarning("GEMBERCORE — ADB Gerekli",
                "Telefon taraması için adb.exe gerekli.\n\n"
                "1) developer.android.com/tools/releases/platform-tools adresinden indir\n"
                "2) 'platform-tools' klasörünü gembercore_v3.py ile aynı yere koy\n"
                "3) Telefonda 'USB hata ayıklama'yı aç\n\nDetay bu sekmenin altında yazıyor.")
            return
        def t():
            bagli,mesaj=self.av.adb.cihaz_bagli_mi()
            if not bagli:
                self.w.after(0,lambda:messagebox.showwarning("GEMBERCORE",f"Telefon hazır değil:\n{mesaj}")); return
            self.w.after(0,lambda:(self.telefon_bar.configure(mode="indeterminate"),self.telefon_bar.start(),
                self._log("[📱] Telefon taraması başladı...","gercek")))
            sonuc=self.av.adb.tara(ilerleme=lambda i,n,p:self.w.after(0,
                lambda:self.telefon_durum.configure(text=f"Taranıyor: {i}/{n}  {p[:30]}")))
            self.w.after(0,lambda:self._telefon_sonuc_goster(sonuc))
        threading.Thread(target=t,daemon=True).start()
    def _telefon_sonuc_goster(self,sonuc):
        try: self.telefon_bar.stop(); self.telefon_bar.configure(mode="determinate"); self.telefon_bar.set(1)
        except: pass
        for i in self.telefon_tree.get_children(): self.telefon_tree.delete(i)
        etiket={"kritik":"🔴 KRİTİK","oyun_uygulama":"🟢 OYUN/UYG","dusuk":"🟡 DÜŞÜK"}
        for grup in ("kritik","oyun_uygulama","dusuk"):
            for paket,aciklama in sonuc[grup]:
                self.telefon_tree.insert("","end",values=(etiket[grup],paket,aciklama),tags=(grup,))
            self._tel_say[grup].configure(text=str(len(sonuc[grup])))
        toplam=sum(len(sonuc[g]) for g in sonuc)
        kritik=len(sonuc["kritik"])
        self.telefon_durum.configure(text=f"✓ Tarama bitti — {toplam} uygulama, {kritik} kritik")
        self._log(f"[📱] Telefon tarandı: {toplam} uygulama, {kritik} kritik, "
                  f"{len(sonuc['oyun_uygulama'])} oyun/uyg, {len(sonuc['dusuk'])} düşük","yesil")
        if kritik>0:
            self.av.adb.bildirim_gonder("⚠ GEMBERCORE",f"{kritik} kritik uygulama bulundu! Kontrol et.")
            messagebox.showwarning("GEMBERCORE — 📱 Telefon",
                f"DİKKAT: {kritik} kritik/şüpheli uygulama bulundu.\nTelefon sekmesinde kırmızı ile listelendi.")
    def _usb_sor(self,d):
        if messagebox.askyesno("GEMBERCORE — USB",f"Yeni cihaz algılandı:\n{d}\n\nTaranayım mı?"):
            self._tarama_baslat([d],"USB Tarama")
    def _pc_bildirim(self,baslik,mesaj):
        """Windows masaüstü (tepsi) bildirimi — ek paket gerekmez (PowerShell balloon)."""
        self._log(f"[USB] {baslik}: {mesaj}","ai")
        if platform.system()!="Windows": return
        try:
            ps=('[void][System.Reflection.Assembly]::LoadWithPartialName("System.Windows.Forms");'
                '$n=New-Object System.Windows.Forms.NotifyIcon;'
                '$n.Icon=[System.Drawing.SystemIcons]::Shield;$n.Visible=$true;'
                f'$n.ShowBalloonTip(7000,"{baslik}","{mesaj}",'
                '[System.Windows.Forms.ToolTipIcon]::Warning);Start-Sleep -Seconds 7;$n.Dispose()')
            subprocess.Popen(["powershell","-NoProfile","-WindowStyle","Hidden","-Command",ps],
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        except: pass
    def _usb_uyari_goster(self,tip,ad,surucu):
        if tip=="telefon":
            self._log(f"📱 TELEFON ALGILANDI: {ad}","gercek")
            self._pc_bildirim("GEMBERCORE — Telefon Algılandı",
                f"{ad} baglandi. Guvenlik taramasi onerilir.")
            self.kalkan.configure(text="●  TELEFON BAĞLANDI",fg=R["amber"])
            # ADB varsa: telefona GERÇEK bildirim gönder + tarama öner
            if self.av.adb.var:
                def t():
                    bagli,mesaj=self.av.adb.cihaz_bagli_mi()
                    if bagli:
                        ok=self.av.adb.bildirim_gonder("🛡 GEMBERCORE",
                            "Telefonunuz guvenlik taramasina alindi.")
                        self.w.after(0,lambda:self._log(
                            f"   ↳ 📲 Telefona bildirim {'gönderildi ✓' if ok else 'gönderilemedi'}","ai"))
                        self.w.after(0,lambda:self._telefon_tara_sor(ad))
                    else:
                        self.w.after(0,lambda:self._log(f"   ↳ ⚠ ADB: {mesaj}","uyari"))
                threading.Thread(target=t,daemon=True).start()
            else:
                mtp=("Telefon içi tarama ve telefona bildirim için ADB gerekir.\n"
                     "ANTİVİRÜS → 📱 TELEFON sekmesinden nasıl kurulacağı yazıyor.\n\n"
                     "(Telefon MTP/dosya aktarımı modunda sürücü harfi verirse,\n"
                     "o sürücü normal taranabilir.)")
                messagebox.showinfo(f"GEMBERCORE — 📱 {ad}",f"Telefon algılandı:\n{ad}\n\n{mtp}")
        elif tip=="usb_bellek" and not surucu:
            self._log(f"🔌 USB cihaz algılandı: {ad}","bilgi")
            self._pc_bildirim("GEMBERCORE — USB Cihaz",f"{ad} baglandi.")

    # ════════ ANTİVİRÜS: TOGGLE ════════
    def _gz_toggle(self):
        if self._av_kartlar["gz"].get():
            if not WATCH_VAR:
                messagebox.showwarning("GEMBERCORE","'watchdog' paketi yüklü değil.\npip install watchdog")
                self._av_kartlar["gz"].deselect(); return
            ev=os.path.expanduser("~")
            yollar=[os.path.join(ev,"Downloads"),os.path.join(ev,"Desktop")]
            if self.av.gz.baslat([y for y in yollar if os.path.isdir(y)]):
                self._log("[AV] Gerçek zamanlı koruma AÇIK (Downloads, Desktop)","yesil")
        else:
            self.av.gz.durdur(); self._log("[AV] Gerçek zamanlı koruma kapatıldı","uyari")
    def _usb_toggle(self):
        if self._av_kartlar["usb"].get():
            self.av.usb.baslat(); self._log("[AV] USB izleme AÇIK","yesil")
        else:
            self.av.usb.durdur(); self._log("[AV] USB izleme kapatıldı","uyari")

    # ════════ SİBER: TOGGLE ════════
    def _sim_toggle(self):
        self.sim_aktif=bool(self._sw["sim"].get())
        if self.sim_aktif:
            self.bas=time.time()
            self._log("═"*58,"baslik"); self._log("  SİMÜLASYON MODU AKTİF (test verisi)","baslik")
            self._log("═"*58,"baslik")
        else: self._log("Simülasyon durduruldu.","uyari")
        self._kalkan_guncelle()
    def _ag_toggle(self):
        if self._sw["ag"].get():
            self.gercek_ag.baslat()
            self._log("🌐 GERÇEK ağ izleme AÇIK — psutil ile aktif bağlantılar izleniyor","gercek")
            self._log("   (Bilgisayarının kendi bağlantılarını izler; saldırı tespitinde uyarır)","bilgi")
        else:
            self.gercek_ag.durdur(); self._log("Gerçek ağ izleme kapatıldı.","uyari")
        self._kalkan_guncelle()
    def _scapy_toggle(self):
        if self._sw["scapy"].get():
            if not SCAPY_VAR:
                messagebox.showwarning("GEMBERCORE","'scapy' yüklü değil.\npip install scapy")
                self._sw["scapy"].deselect(); return
            if not yonetici_mi():
                messagebox.showwarning("GEMBERCORE","Paket yakalama için programı YÖNETİCİ olarak çalıştırmalısın.")
                self._sw["scapy"].deselect(); return
            if self.scapy_iz.baslat():
                self._log("🌐 Scapy paket yakalama AÇIK (yönetici modu)","gercek")
        else:
            self.scapy_iz.durdur(); self._log("Scapy kapatıldı.","uyari")
        self._kalkan_guncelle()
    def _engel_toggle(self):
        if self._sw["engel"].get():
            if not yonetici_mi():
                if not messagebox.askyesno("GEMBERCORE — DİKKAT",
                    "Otomatik engelleme GERÇEK güvenlik duvarı kuralları ekler (netsh/iptables).\n\n"
                    "• Yönetici değilsin, engelleme başarısız olabilir.\n"
                    "• Yanlış IP engellenirse internet bağlantın kesilebilir.\n"
                    "• 'Engelleri Kaldır' ile geri alabilirsin.\n\nYine de açılsın mı?"):
                    self._sw["engel"].deselect(); return
            self.siber.a["oto_engel"]=True
            self._log("⚠ OTOMATİK ENGELLEME AÇIK — gerçek firewall kuralları eklenecek","ddos")
        else:
            self.siber.a["oto_engel"]=False; self._log("Otomatik engelleme kapatıldı.","uyari")
        self._kalkan_guncelle()
    def _ips_toggle(self):
        if self._sw["ips"].get():
            if not yonetici_mi():
                if not messagebox.askyesno("GEMBERCORE — Aktif Savunma",
                    "Aktif Savunma (IPS), yüksek riskli saldırgan/C2 IP'lerini ANINDA "
                    "gerçek firewall'a ekler.\n\n• Yönetici değilsin, engelleme başarısız olabilir.\n"
                    "• Yanlış IP engellenirse bağlantı kesilebilir.\n\nAçılsın mı?"):
                    self._sw["ips"].deselect(); return
            self.siber.aktif_savunma.aktif=True
            self._log("⚡ AKTİF SAVUNMA (IPS) AÇIK — C2/yüksek tehdit anında engellenecek","ddos")
        else:
            self.siber.aktif_savunma.aktif=False
            self._log("Aktif Savunma kapatıldı.","uyari")
    def _kalkan_guncelle(self):
        aktif=[]
        if self._sw["ag"].get(): aktif.append("Ağ")
        if self._sw["scapy"].get(): aktif.append("Paket")
        if self.av.gz.aktif: aktif.append("RT")
        if aktif:
            self.kalkan.configure(text=f"●  KORUMA AKTİF: {'+'.join(aktif)}",fg=R["yesil"])
        elif self.sim_aktif:
            self.kalkan.configure(text="●  SİMÜLASYON",fg=R["mor"])

    # ════════ SİBER: BUTONLAR ════════
    def _jrapor(self):
        d=self.rapor.json_rapor(); self._log(f"📄 JSON rapor: {d}","yesil")
    def _trapor(self):
        d=self.rapor.txt_rapor(); self._log(f"📋 TXT rapor: {d}","yesil")
    def _sikayet(self):
        if not self.siber.gecmis:
            messagebox.showinfo("GEMBERCORE","Henüz kayıtlı saldırı yok. Önce koruma çalıştır."); return
        d=ctk.CTkInputDialog(text="Dilekçeye yazılacak Ad Soyad (boş bırakabilirsin):",
            title="Siber Suç Şikayeti")
        ad=d.get_input() or ""
        dosya=self.rapor.sikayet_dilekcesi(ad_soyad=ad)
        self._log(f"⚖ Şikayet dilekçesi oluşturuldu: {dosya}","ai")
        messagebox.showinfo("GEMBERCORE — Şikayet Dilekçesi",
            f"Dilekçe hazırlandı:\n{dosya}\n\nBu dosyayı yazdır, imzala ve BİZZAT teslim et:\n"
            "• Cumhuriyet Başsavcılığı\n• Siber Suçlarla Mücadele Şube Müdürlüğü\n"
            "• EGM online ihbar: onlineislemler.egm.gov.tr/sayfalar/ihbar.aspx\n\n"
            "Not: İmzalı dilekçeyi e-posta ile gönderme, elden teslim et.")
    def _ai_test(self):
        self._log("🤖 Groq AI test ediliyor...","ai")
        def t():
            s=self.siber.ai.test()
            self.w.after(0,lambda:(self._log(f"   {s}","ai"),
                self.ayar_sonuc.configure(text=s) if hasattr(self,"ayar_sonuc") else None))
        threading.Thread(target=t,daemon=True).start()
    def _engel_kaldir(self):
        n=len(self.siber.fw.engellenen); self.siber.fw.hepsini_kaldir()
        self.siber.tk.engellenen.clear()
        self._log(f"🚫 {n} firewall kuralı kaldırıldı.","yesil")
    def _log_temizle(self):
        self.log_t.configure(state="normal"); self.log_t.delete("1.0","end"); self.log_t.configure(state="disabled")

    # ════════ ARAÇLAR: GÜVENLİK SKORU ════════
    def _skor_hesapla(self):
        def t():
            s=self.guv_skor.hesapla(self.siber,self.av)
            self.w.after(0,lambda:self._skor_goster(s))
        threading.Thread(target=t,daemon=True).start()
    def _skor_goster(self,s):
        renk=R["yesil"] if s["puan"]>=80 else R["sari"] if s["puan"]>=55 else R["kirmizi"]
        self.skor_lbl.configure(text=f"{s['puan']}",fg=renk)
        self.skor_harf.configure(text=f"Not: {s['harf']}",fg=renk)
        self.skor_detay.configure(state="normal"); self.skor_detay.delete("1.0","end")
        self.skor_detay.insert("end",f"GÜVENLİK DEĞERLENDİRMESİ — {s['puan']}/100 ({s['harf']})\n{'─'*50}\n\n")
        for d in s["detay"]: self.skor_detay.insert("end",f"  {d}\n")
        self.skor_detay.configure(state="disabled")
        self._log(f"[🏆] Güvenlik skoru: {s['puan']}/100 ({s['harf']})","yesil" if s["puan"]>=70 else "uyari")

    # ════════ ARAÇLAR: İŞLEM İZLEYİCİ ════════
    def _islem_yenile(self):
        def t():
            sonuc=self.islem_iz.tara()
            self.w.after(0,lambda:self._islem_goster(sonuc))
        threading.Thread(target=t,daemon=True).start()
    def _islem_goster(self,sonuc):
        for i in self.islem_tree.get_children(): self.islem_tree.delete(i)
        for s in sonuc[:200]:
            self.islem_tree.insert("","end",values=(s["pid"],s["ad"],
                f"{s['cpu']:.0f}",f"{s['ram']:.1f}",s["risk"],s["notlar"][:50]),tags=(s["seviye"],))
        uyari=sum(1 for s in sonuc if s["risk"]>=40)
        self.islem_lbl.configure(text=f"{len(sonuc)} işlem | {uyari} şüpheli",
            fg=R["kirmizi"] if uyari>0 else R["yesil"])

    # ════════ ARAÇLAR: BAŞLANGIÇ TARAYICI ════════
    def _baslangic_tara(self):
        def t():
            sonuc=self.baslangic.tara()
            self.w.after(0,lambda:self._baslangic_goster(sonuc))
        threading.Thread(target=t,daemon=True).start()
    def _baslangic_goster(self,sonuc):
        for i in self.baslangic_tree.get_children(): self.baslangic_tree.delete(i)
        for s in sonuc:
            self.baslangic_tree.insert("","end",values=(s["ad"],s["tur"],s["deger"][:60],s["notlar"]))
        self._log(f"[🚀] Başlangıç taraması: {len(sonuc)} program bulundu","bilgi")

    # ════════ ARAÇLAR: AĞ TRAFİK ════════
    def _ag_trafik_tara(self):
        def t():
            sonuc=self.ag_trafik.tara()
            self.w.after(0,lambda:self._ag_trafik_goster(sonuc))
        threading.Thread(target=t,daemon=True).start()
    def _ag_trafik_goster(self,sonuc):
        for i in self.ag_trafik_tree.get_children(): self.ag_trafik_tree.delete(i)
        for s in sonuc:
            self.ag_trafik_tree.insert("","end",values=(s["ad"],s["baglanti"],
                s.get("uzak_ip","—")[:30],s.get("portlar","—")[:20],s["notlar"][:40]))
        self._log(f"[🌐] Ağ trafik: {len(sonuc)} program bağlantı kuruyor","bilgi")

    # ════════ ARAÇLAR: DİSK TEMİZLEYİCİ ════════
    def _disk_analiz(self):
        def t():
            sonuc=self.disk_temiz.analiz()
            self.w.after(0,lambda:self._disk_goster(sonuc))
        threading.Thread(target=t,daemon=True).start()
    def _disk_goster(self,sonuc):
        self._disk_verisi=sonuc
        for i in self.disk_tree.get_children(): self.disk_tree.delete(i)
        toplam_mb=0
        for kat,d in sonuc.items():
            self.disk_tree.insert("","end",iid=kat,values=(kat,d["dosya"],f"{d['boyut_mb']:.1f}"))
            toplam_mb+=d["boyut_mb"]
        self.disk_toplam_lbl.configure(text=f"Toplam: {toplam_mb:.0f} MB temizlenebilir")
        self._log(f"[🧹] Disk analizi: {toplam_mb:.0f} MB temizlenebilir","bilgi")
    def _disk_temizle(self):
        sec=self.disk_tree.selection()
        if not sec: messagebox.showinfo("GEMBERCORE","Önce temizlenecek kategorileri seç."); return
        if not messagebox.askyesno("GEMBERCORE — Disk Temizle",
            f"{len(sec)} kategori temizlenecek. Geçici dosyalar silinir.\nDevam edilsin mi?"): return
        def t():
            toplam_s=0; toplam_mb=0
            for kat in sec:
                d=self._disk_verisi.get(kat)
                if d:
                    s,mb=self.disk_temiz.temizle(kat,d["yollar"])
                    toplam_s+=s; toplam_mb+=mb
            self.w.after(0,lambda:(
                self._log(f"[🧹] Temizlendi: {toplam_s} dosya, {toplam_mb:.0f} MB kazanıldı","yesil"),
                messagebox.showinfo("GEMBERCORE",f"Temizlik tamamlandı:\n{toplam_s} dosya silindi\n{toplam_mb:.0f} MB alan kazanıldı"),
                self._disk_analiz()))
        threading.Thread(target=t,daemon=True).start()

    # ════════ ARAÇLAR: TEHDİT LOGLARI ════════
    def _log_yenile(self):
        for i in self.log_tree.get_children(): self.log_tree.delete(i)
        kayitlar=self.av.tehdit_log.liste(500)
        for r in kayitlar:
            self.log_tree.insert("","end",iid=str(r[0]),values=(r[0],r[1][:19],r[2],r[3],
                r[4],r[7],r[8]),tags=(r[4],))
        ist=self.av.tehdit_log.istatistik()
        self.log_ist_lbl.configure(text=f"Toplam: {ist['toplam']} | Kritik: {ist['kritik']} | Yüksek: {ist['yuksek']}")
    def _log_secildi(self,e=None):
        sec=self.log_tree.selection()
        if not sec: return
        kayitlar={str(r[0]):r for r in self.av.tehdit_log.liste(500)}
        r=kayitlar.get(sec[0])
        if not r: return
        self.log_detay.configure(state="normal"); self.log_detay.delete("1.0","end")
        self.log_detay.insert("end",f"AD: {r[2]}\nTÜR: {r[3]}\nSEVİYE: {r[4]}\n"
            f"SEBEP: {r[5]}\nYOL: {r[6]}\nKAYNAK: {r[7]} | DURUM: {r[8]}\n")
        if r[9]: self.log_detay.insert("end",f"\n🤖 AI AÇIKLAMA:\n{r[9]}\n")
        self.log_detay.configure(state="disabled")
    def _log_ai_acikla(self):
        sec=self.log_tree.selection()
        if not sec: messagebox.showinfo("GEMBERCORE","Önce bir tehdit seç."); return
        log_id=sec[0]
        kayitlar={str(r[0]):r for r in self.av.tehdit_log.liste(500)}
        r=kayitlar.get(log_id)
        if not r: return
        self._log("[📋] AI tehdidi açıklıyor...","ai")
        def t():
            d=self.siber.ai.virus_analiz(r[2],r[3],r[5])
            aciklama=(f"{d.get('aciklama','')}\nTehlike: {d.get('tehlike','—')}\n"
                      f"Temizleme: {', '.join(d.get('temizleme',[]))}\n"
                      f"Güvenli mi: {d.get('guvenli_mi','—')} (kaynak: {d.get('kaynak','?')})")
            self.av.tehdit_log.aciklama_guncelle(int(log_id),aciklama)
            self.w.after(0,lambda:(self._log_secildi(),self._log(f"[📋] AI açıklaması eklendi ({d.get('kaynak','?')})","yesil")))
        threading.Thread(target=t,daemon=True).start()
    def _log_db_temizle(self):
        if not messagebox.askyesno("GEMBERCORE","Tüm tehdit logları silinsin mi?"): return
        self.av.tehdit_log.temizle(); self._log_yenile()
        self.log_detay.configure(state="normal"); self.log_detay.delete("1.0","end"); self.log_detay.configure(state="disabled")

    # ════════ ARAÇLAR: RAM TARAMA ════════
    def _ram_tara(self):
        if not yonetici_mi():
            if not messagebox.askyesno("GEMBERCORE — RAM Tarama",
                "Bellek taraması için yönetici yetkisi gerekir.\n"
                "Yönetici değilsin, çoğu işlem okunamayacak.\n\nYine de denensin mi?"): return
        self.ram_bar.configure(mode="indeterminate"); self.ram_bar.start()
        self.ram_lbl.configure(text="Bellek taranıyor...")
        for i in self.ram_tree.get_children(): self.ram_tree.delete(i)
        def t():
            sonuc=self.av.bellek.tara(ilerleme=lambda i,n,ad:self.w.after(0,
                lambda:self.ram_lbl.configure(text=f"Taranıyor: {i}/{n}  {ad[:25]}")))
            self.w.after(0,lambda:self._ram_goster(sonuc))
        threading.Thread(target=t,daemon=True).start()
    def _ram_goster(self,sonuc):
        try: self.ram_bar.stop(); self.ram_bar.configure(mode="determinate"); self.ram_bar.set(1)
        except: pass
        for s in sonuc:
            self.ram_tree.insert("","end",values=(s["pid"],s["ad"],s["risk"],
                ", ".join(s["imzalar"])),tags=("tehdit",))
        self.ram_lbl.configure(text=f"✓ Tarama bitti — {len(sonuc)} işlemde şüpheli imza bulundu",
            fg=R["kirmizi"] if sonuc else R["yesil"])
        self._log(f"[🧠] RAM taraması: {len(sonuc)} şüpheli işlem","yesil" if not sonuc else "ddos")

    # ════════ ARAÇLAR: AI İSTİHBARAT ════════
    def _istihbarat_toggle(self):
        if self.istihbarat_sw.get():
            self.istihbarat.baslat(); self._log("[🔔] Saatlik AI istihbarat AÇIK","yesil")
        else:
            self.istihbarat.durdur(); self._log("[🔔] Saatlik istihbarat kapatıldı","uyari")
    def _istihbarat_simdi(self):
        self.istihbarat_zaman.configure(text="Çalışıyor...")
        self.istihbarat.simdi_calistir()
    def _istihbarat_geldi(self,cveler,ozet):
        def g():
            self.istihbarat_zaman.configure(text=f"Son: {datetime.now().strftime('%H:%M')}")
            self.istihbarat_ozet.configure(text=f"🤖 {ozet}")
            for i in self.istihbarat_tree.get_children(): self.istihbarat_tree.delete(i)
            for c in cveler:
                self.istihbarat_tree.insert("","end",values=(c["id"],f"{c['puan']}",c["aciklama"]),
                    tags=("kritik",) if c["kritik"] else ())
            self._log(f"[🔔] İstihbarat güncellendi: {len(cveler)} yeni CVE","ai")
        self.w.after(0,g)

    # ════════ ARAÇLAR: OYUN MODU ════════
    def _oyun_log(self,m):
        if not hasattr(self,"oyun_log"): return
        self.oyun_log.configure(state="normal"); self.oyun_log.insert("end",
            f"[{datetime.now().strftime('%H:%M:%S')}] {m}\n")
        self.oyun_log.see("end"); self.oyun_log.configure(state="disabled")
    def _oyun_modu_toggle(self):
        if not self.oyun_modu.aktif:
            self.oyun_btn.configure(text="Açılıyor...",state="disabled")
            def t():
                sonuc=self.oyun_modu.baslat()
                self.w.after(0,lambda:self._oyun_acildi(sonuc))
            threading.Thread(target=t,daemon=True).start()
        else:
            self.oyun_modu.durdur()
            self.oyun_durum.configure(text="● Oyun Modu kapalı",fg=R["soluk"])
            self.oyun_btn.configure(text="🎮 Oyun Modunu Aç",fg_color=R["yesil2"],
                hover_color=R["yesil"],state="normal")
            self._oyun_log("Oyun Modu kapatıldı, öncelikler normale döndü.")
            self._log("[🎮] Oyun Modu kapatıldı","bilgi")
    def _oyun_acildi(self,sonuc):
        self.oyun_durum.configure(text="● OYUN MODU AKTİF",fg=R["yesil"])
        self.oyun_btn.configure(text="🎮 Oyun Modunu Kapat",fg_color=R["kirmizi2"],
            hover_color=R["kirmizi"],state="normal")
        self._oyun_log(f"Oyun Modu açıldı: {sonuc['kisilan']} arka plan uygulaması kısıldı, "
                       f"{sonuc['ram_mb']:.0f} MB RAM temizlendi.")
        if sonuc.get("oyun"): self._oyun_log(f"Algılanan oyun: {sonuc['oyun']} — yüksek öncelik verildi.")
        self._log(f"[🎮] Oyun Modu AÇIK — {sonuc['ram_mb']:.0f} MB temizlendi","yesil")
    def _ram_temizle_manuel(self):
        def t():
            mb=self.oyun_modu.ram_temizle()
            self.w.after(0,lambda:(self._oyun_log(f"RAM temizlendi: {mb:.0f} MB boşaltıldı."),
                self._log(f"[🧹] RAM temizlendi: {mb:.0f} MB","yesil")))
        threading.Thread(target=t,daemon=True).start()
    def _oyun_oto_toggle(self):
        if self.oyun_oto_sw.get():
            self.oyun_izleyici.baslat(); self._oyun_log("Otomatik oyun algılama AÇIK.")
            self._log("[🎮] Otomatik oyun modu izleme açık","yesil")
        else:
            self.oyun_izleyici.durdur(); self._oyun_log("Otomatik oyun algılama kapalı.")
    def _oyun_modu_olay(self,olay,oyun,sonuc):
        def g():
            if olay=="acildi":
                self.oyun_durum.configure(text=f"● OYUN MODU AKTİF — {oyun}",fg=R["yesil"])
                self._oyun_log(f"🎮 Oyun algılandı: {oyun} — Oyun Modu otomatik açıldı "
                               f"({sonuc.get('ram_mb',0):.0f} MB temizlendi).")
                self._tepsi_bildirim("GEMBERCORE Oyun Modu",f"{oyun} icin oyun modu acildi.")
            else:
                self.oyun_durum.configure(text="● Oyun Modu kapalı",fg=R["soluk"])
                self._oyun_log("Oyun kapandı — normal moda dönüldü.")
        self.w.after(0,g)
    def _oyun_gosterge_guncelle(self):
        try:
            self._oyun_kart["cpu"].configure(text=f"%{psutil.cpu_percent():.0f}")
            self._oyun_kart["ram"].configure(text=f"%{psutil.virtual_memory().percent:.0f}")
            oyun=self.oyun_modu.oyun_calisiyor_mu()
            self._oyun_kart["oyun"].configure(text=oyun[:16] if oyun else "Yok")
        except: pass
        self.w.after(3000,self._oyun_gosterge_guncelle)

    # ════════ SİSTEM TEPSİSİ (TRAY) ════════
    def _tray_baslat(self):
        if not TRAY_VAR or self.tray: return
        try:
            img=PILImage.new("RGB",(64,64),(10,14,20))
            dr=PILDraw.Draw(img)
            dr.ellipse([12,12,52,52],outline=(255,122,0),width=5)
            dr.text((26,22),"G",fill=(255,122,0))
            menu=pystray.Menu(
                pystray.MenuItem("GEMBERCORE'u Göster",self._tray_goster,default=True),
                pystray.MenuItem("Güvenlik Skoru",lambda:self.w.after(0,lambda:(self._menu_sec("araclar"),self._tray_goster()))),
                pystray.MenuItem("Çıkış",self._tray_cikis))
            self.tray=pystray.Icon("GEMBERCORE","GEMBERCORE V3.0",menu=menu)
            threading.Thread(target=self.tray.run,daemon=True).start()
        except Exception as e:
            log.warning(f"Tray: {e}")
    def _tray_goster(self,*a):
        self.w.after(0,self.w.deiconify)
    def _tray_cikis(self,*a):
        if self.tray:
            try: self.tray.stop()
            except: pass
        self.w.after(0,self._gercek_kapat)

    # ════════ LOG YARDIMCILARI ════════
    def _log(self,m,t="bilgi"):
        if not hasattr(self,"log_t"): return
        self.log_t.configure(state="normal"); self.log_t.insert("end",m+"\n",t)
        # Log kutusu sonsuz büyümesin: 1000 satırı geçince baştan kırp
        try:
            satir=int(self.log_t.index("end-1c").split(".")[0])
            if satir>1000: self.log_t.delete("1.0",f"{satir-800}.0")
        except: pass
        self.log_t.see("end"); self.log_t.configure(state="disabled")
    def _ayakizi_log(self,o):
        p=o.sahte_ayakizi
        self.ayakizi_t.configure(state="normal")
        self.ayakizi_t.insert("end",f"[{o.zaman.strftime('%H:%M:%S')}] {o.ip} → sahte kimlik gösterildi\n"
            f"   OS: {p.get('os','?')} | Host: {p.get('hostname','?')} | Uptime: {p.get('uptime','?')}g\n"
            f"   Açık portlar: {', '.join(str(s['port']) for s in p.get('portlar',[]))}\n"
            f"   Sahte açıklıklar: {', '.join(p.get('acikliklar',[]))}\n")
        self.ayakizi_t.see("end"); self.ayakizi_t.configure(state="disabled")
    def _parmak_log(self,o):
        pr=self.siber.parmak.al(o.ip)
        if not pr: return
        self.parmak_t.configure(state="normal")
        self.parmak_t.insert("end",f"[{o.zaman.strftime('%H:%M:%S')}] {o.ip} → PIZ:{o.parmak_izi} | "
            f"Saldırı:{pr.get('sayi',0)} | Farklı IP:{len(pr.get('ipler',set()))} | Risk:{pr.get('risk',0)}\n")
        self.parmak_t.see("end"); self.parmak_t.configure(state="disabled")
    def _ai_log(self,o):
        if getattr(o,"_ai_yazildi",False): return
        o._ai_yazildi=True; a=o.ai_analiz
        self.ai_t.configure(state="normal")
        self.ai_t.insert("end",f"\n[{o.zaman.strftime('%H:%M:%S')}] {o.tip} — {o.ip} (kaynak: {a.get('kaynak','?')})\n"
            f"   Açıklama: {a.get('aciklama','—')}\n   Tehdit: {a.get('tehdit','—')}\n"
            f"   Amaç: {a.get('amac','—')}\n   Savunma: {', '.join(a.get('savunma',[]))}\n")
        self.ai_t.see("end"); self.ai_t.configure(state="disabled")
        self.ai_lbl.configure(text=self.siber.ai.durum())
    def _ag_bilgi(self):
        self.ag_t.configure(state="normal"); self.ag_t.delete("1.0","end")
        try:
            self.ag_t.insert("end","AĞ ARAYÜZLERİ\n"+"─"*50+"\n")
            for iface,addrs in psutil.net_if_addrs().items():
                ip=next((a.address for a in addrs if a.family==socket.AF_INET),"—")
                self.ag_t.insert("end",f"  {iface[:24]:<26} {ip}\n")
            self.ag_t.insert("end",f"\nAKTİF BAĞLANTI: {len(psutil.net_connections(kind='inet'))}\n")
        except Exception as e:
            self.ag_t.insert("end",f"Bilgi alınamadı: {e}\n")
        self.ag_t.configure(state="disabled")

    # ════════ İSTATİSTİK & GRAFİK ════════
    def _ist_guncelle(self):
        ist=self.siber.ist()
        for k in ("olay","gercek","engellenen","honeypot","parmak","tor","kara","db"):
            if k in self._sk:
                v={"olay":ist["olay"],"gercek":ist["gercek"],"engellenen":ist["engellenen"],
                   "honeypot":ist["honeypot"],"parmak":ist["parmak"],"tor":ist["tor"],
                   "kara":ist["kara"],"db":ist["db"]}[k]
                self._sk[k].configure(text=f"{v:,}")
        self.ai_lbl.configure(text=self.siber.ai.durum())
    def _geo_guncelle(self):
        ulk=Counter(o.ulke for o in self.olaylar if o.ulke not in ("?","Yerel (LAN)"))
        if not ulk: return
        c=self.geo_c; c.delete("all")
        w=max(c.winfo_width(),420); h=max(c.winfo_height(),200); mx=max(ulk.values())
        ren=[R["kirmizi"],R["turuncu"],R["sari"],R["yesil"],R["cyan"],R["mavi"],R["mor"],R["pembe"]]
        for i,(u,s) in enumerate(ulk.most_common(8)):
            x=40+i*(w-80)//8; bh=int((s/mx)*(h-50)); r=ren[i%len(ren)]
            c.create_rectangle(x,h-30-bh,x+34,h-30,fill=r,outline="")
            c.create_text(x+17,h-15,text=u[:6],font=("Consolas",7),fill=r)
            c.create_text(x+17,h-35-bh,text=str(s),font=("Consolas",8,"bold"),fill=r)
        self.geo_t.configure(state="normal"); self.geo_t.delete("1.0","end")
        for u,s in ulk.most_common(): self.geo_t.insert("end",f"  {u:<32} {s} saldırı\n")
        self.geo_t.configure(state="disabled")

    # ════════ DÖNGÜLER ════════
    def _dongular(self):
        self._saat(); self._sim_dongu()
    def _saat(self):
        self.saat.configure(text=datetime.now().strftime("%H:%M:%S"))
        if self.sim_aktif and self.bas:
            pass
        self.w.after(1000,self._saat)
    def _sim_dongu(self):
        if self.sim_aktif and random.random()<0.30:
            tipler=[("DDoS","2400 paket/s","TCP"),("SYN_FLOOD","SYN seli","SYN"),
                ("UDP_FLOOD","UDP doyum","UDP"),("PORT_TARAMA","Port tarama","TCP"),
                ("BRUTE_FORCE","SSH brute force","TCP"),("HTTP_FLOOD","Web seli","HTTP"),
                ("ANOMALI","ML anomali","TCP"),("BOTNET","C2 trafiği","TCP"),
                ("TOR_VPN","Tor çıkışı","TCP"),("EXFILTRATION","Veri sızıntısı","TCP"),
                ("SUPHELI_PORT","Şüpheli port","TCP")]
            tip,detay,prot=random.choice(tipler)
            ip=".".join(str(random.randint(1,254)) for _ in range(4))
            o=SaldiriOlayi(ip=ip,tip=tip,detay=detay,protokol=prot,gercek=False,
                ulke=random.choice(["Rusya (RU)","Çin (CN)","ABD (US)","Almanya (DE)",
                    "Hollanda (NL)","İran (IR)","Brezilya (BR)","Hindistan (IN)"]),
                tor_vpn=random.random()<0.15)
            o.sahte_ayakizi=self.siber.ayakizi.profil(ip)
            o.engellendi=random.random()>0.6; o.honeypot=not o.engellendi and random.random()>0.5
            self.siber.parmak.kaydet(o)
            self._s_isle(o); self.siber.ai.analiz_async(o)
        self.w.after(1100,self._sim_dongu)

    # ════════ OTOMATİK BAŞLATMA & ARKA PLAN ════════
    def _otobaslat_toggle(self):
        if self.otobaslat_sw.get():
            ok,mesaj=self.oto_baslat.ekle()
            self._log(f"[⚙] {mesaj}","yesil" if ok else "uyari")
            if not ok: self.otobaslat_sw.deselect()
        else:
            ok,mesaj=self.oto_baslat.kaldir()
            self._log(f"[⚙] {mesaj}","bilgi")
    def _tepsi_bildirim(self,baslik,mesaj):
        if platform.system()!="Windows": return
        try:
            ps=('[void][System.Reflection.Assembly]::LoadWithPartialName("System.Windows.Forms");'
                '$n=New-Object System.Windows.Forms.NotifyIcon;'
                '$n.Icon=[System.Drawing.SystemIcons]::Shield;$n.Visible=$true;'
                f'$n.ShowBalloonTip(5000,"{baslik}","{mesaj}",'
                '[System.Windows.Forms.ToolTipIcon]::Info);Start-Sleep -Seconds 5;$n.Dispose()')
            subprocess.Popen(["powershell","-NoProfile","-WindowStyle","Hidden","-Command",ps],
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        except: pass
    def _kapat(self):
        # Arka planda kal seçili mi? -> sistem tepsisine küçült
        if hasattr(self,"arkaplan_sw") and self.arkaplan_sw.get():
            self.w.withdraw()
            if TRAY_VAR:
                self._tray_baslat()
                self._tepsi_bildirim("GEMBERCORE","Sistem tepsisinde çalışıyor. Sağ tık → Göster/Çıkış.")
            else:
                self._tepsi_bildirim("GEMBERCORE","Arka planda çalışıyor. "
                    "Tepsi simgesi için: pip install pystray pillow")
            return
        self._gercek_kapat()
    def _gercek_kapat(self):
        self.sim_aktif=False
        try:
            self.gercek_ag.durdur(); self.scapy_iz.durdur(); self.av.gz.durdur(); self.av.usb.durdur()
            self.istihbarat.durdur(); self.oyun_izleyici.durdur()
            if self.oyun_modu.aktif: self.oyun_modu.durdur()
        except: pass
        self.w.destroy()

# ════════════════════════════════════════════════════════════════
SURUM="3.0.0"
SURUM_AD="GEMBERCORE V3.0"

def _banner():
    return (
"""
   ██████╗ ███████╗███╗   ███╗██████╗ ███████╗██████╗  ██████╗ ██████╗ ██████╗ ███████╗
  ██╔════╝ ██╔════╝████╗ ████║██╔══██╗██╔════╝██╔══██╗██╔════╝██╔═══██╗██╔══██╗██╔════╝
  ██║  ███╗█████╗  ██╔████╔██║██████╔╝█████╗  ██████╔╝██║     ██║   ██║██████╔╝█████╗
  ██║   ██║██╔══╝  ██║╚██╔╝██║██╔══██╗██╔══╝  ██╔══██╗██║     ██║   ██║██╔══██╗██╔══╝
  ╚██████╔╝███████╗██║ ╚═╝ ██║██████╔╝███████╗██║  ██║╚██████╗╚██████╔╝██║  ██║███████╗
   ╚═════╝ ╚══════╝╚═╝     ╚═╝╚═════╝ ╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚═════╝ ╚═╝  ╚═╝╚══════╝
            GEMBERCORE V3.0  —  ANTİVİRÜS + SİBER KORUMA SÜİTİ
""")

def _cli_yardim():
    print(_banner())
    print(f"""  GEMBERCORE V3.0 — Komut Satırı Kullanımı
  {'='*58}
  python gembercore_v3.py [komut] [seçenek]

  KOMUTLAR:
    (komutsuz)            Grafik arayüzü (GUI) başlat
    --kur                 Gerekli paketleri kur + .env oluştur
    --tara <yol>          Belirtilen klasörü/dosyayı tara
    --tara-hizli          Masaüstü + İndirilenler hızlı tarama
    --ram-tara            Bellekteki (RAM) şüpheli süreçleri tara
    --durum               Sistem güvenlik durumunu göster
    --skor                Güvenlik skorunu hesapla
    --ag-izle <saniye>    Ağ bağlantılarını izle (varsayılan 10sn)
    --islemler            Şüpheli çalışan süreçleri listele
    --baslangic           Başlangıç programlarını tara
    --disk-analiz         Temizlenebilir disk alanını göster
    --cve                 Güncel kritik CVE'leri çek (AI yorumlu)
    --telefon-tara        Bağlı telefonu tara (ADB gerekir)
    --rapor               Güvenlik raporu üret (TXT)
    --surum / --version   Sürüm bilgisini göster
    --yardim / --help     Bu yardım ekranını göster

  ÖRNEKLER:
    python gembercore_v3.py --tara C:\\Users\\admin\\Downloads
    python gembercore_v3.py --durum
    python gembercore_v3.py --tara-hizli

  Platform: {platform.system()} {platform.release()}
  {'='*58}
""")

def _cli_durum():
    print(_banner())
    print(f"  GEMBERCORE V3.0 — Sistem Durumu\n  {'='*50}")
    print(f"  Sürüm           : {SURUM}")
    print(f"  Platform        : {platform.system()} {platform.release()}")
    print(f"  Python          : {platform.python_version()}")
    print(f"  Yönetici yetkisi: {'✓ VAR' if yonetici_mi() else '✗ YOK'}")
    print(f"  {'-'*50}")
    print(f"  AI (yapay zeka) : {'✓' if (GROQ_VAR or True) else '✗'} (.env anahtarına bağlı)")
    print(f"  YARA kuralları  : {'✓ Yüklü' if YARA_VAR else '✗ Yok (pip install yara-python)'}")
    print(f"  PE analizi      : {'✓ Yüklü' if PE_VAR else '✗ Yok (pip install pefile)'}")
    print(f"  ML (scikit)     : {'✓ Yüklü' if ML_VAR else '✗ Yok'}")
    print(f"  Gerçek zamanlı  : {'✓ Yüklü' if WATCH_VAR else '✗ Yok (watchdog)'}")
    print(f"  Paket yakalama  : {'✓ Yüklü' if SCAPY_VAR else '✗ Yok (scapy)'}")
    print(f"  Sistem tepsisi  : {'✓ Yüklü' if TRAY_VAR else '✗ Yok (pystray)'}")
    print(f"  RAR/7z arşiv    : {'✓' if RAR_VAR else '✗'} RAR / {'✓' if SZ_VAR else '✗'} 7z")
    print(f"  {'='*50}")

def _cli_tara(hedef):
    print(_banner()); print(f"  TARAMA: {hedef}\n  {'='*50}")
    av=AntivirusVT()
    bulunan=[]
    def bulundu(t):
        bulunan.append(t)
        print(f"  [{t.seviye:<7}] {t.tip:<22} {t.ad}")
        print(f"            └─ {t.sebep}")
    if os.path.isfile(hedef):
        t=av.tarayici.dosya_tara(hedef)
        if t: bulundu(t)
        print(f"\n  1 dosya tarandı.")
    elif os.path.isdir(hedef):
        say=[0]
        def ilerleme(n,yol):
            say[0]=n
            if n%50==0: print(f"  ... {n} dosya tarandı",end="\r")
        av.tarayici.klasor_tara(hedef,ilerleme=ilerleme,bulundu=bulundu)
        print(f"\n  {say[0]} dosya tarandı, {av.tarayici.atlanan} atlandı.")
    else:
        print(f"  [HATA] Yol bulunamadı: {hedef}"); return
    print(f"  {'-'*50}")
    print(f"  SONUÇ: {len(bulunan)} tehdit bulundu.")
    if bulunan:
        kr=sum(1 for t in bulunan if t.seviye=="KRİTİK")
        print(f"  Kritik: {kr} | Diğer: {len(bulunan)-kr}")
    print(f"  {'='*50}")

def _cli_tara_hizli():
    ev=os.path.expanduser("~")
    hedefler=[os.path.join(ev,"Downloads"),os.path.join(ev,"Desktop"),
              os.path.join(ev,"İndirilenler"),os.path.join(ev,"Masaüstü")]
    hedefler=[h for h in hedefler if os.path.isdir(h)]
    print(_banner()); print(f"  HIZLI TARAMA: {len(hedefler)} konum\n  {'='*50}")
    av=AntivirusVT(); toplam=0; bulunan=[]
    for h in hedefler:
        print(f"  → {h}")
        av.tarayici.klasor_tara(h,bulundu=lambda t:(bulunan.append(t),
            print(f"     [{t.seviye}] {t.tip} — {t.ad}")))
        toplam+=av.tarayici.taranan
    print(f"  {'-'*50}\n  {toplam} dosya tarandı, {len(bulunan)} tehdit.\n  {'='*50}")

def _cli_ram_tara():
    print(_banner()); print(f"  RAM (BELLEK) TARAMA\n  {'='*50}")
    if not yonetici_mi(): print("  [!] Yönetici değilsin, çoğu süreç okunamayabilir.\n")
    bt=BellekTarayici()
    sonuc=bt.tara(ilerleme=lambda i,n,ad:print(f"  ... {i}/{n} {ad[:30]}",end="\r"))
    print(" "*60,end="\r")
    if sonuc:
        for s in sonuc:
            print(f"  [RİSK {s['risk']}] PID {s['pid']} {s['ad']}")
            print(f"            └─ {', '.join(s['imzalar'])}")
    else:
        print("  ✓ Bellekte şüpheli imza bulunamadı.")
    print(f"  {'='*50}")

def _cli_skor():
    print(_banner()); print(f"  GÜVENLİK SKORU\n  {'='*50}")
    gs=GuvenlikSkoru()
    s=gs.hesapla()
    print(f"\n        ╔═══════════════╗")
    print(f"        ║   {s['puan']:>3}/100     ║   Not: {s['harf']}")
    print(f"        ╚═══════════════╝\n")
    for d in s["detay"]: print(f"  {d}")
    print(f"  {'='*50}")

def _cli_islemler():
    print(_banner()); print(f"  ŞÜPHELİ SÜREÇLER\n  {'='*50}")
    iz=IslemIzleyici(); sonuc=iz.tara()
    supheli=[s for s in sonuc if s["risk"]>=40]
    if supheli:
        for s in supheli:
            print(f"  [RİSK {s['risk']:>3}] {s['ad']:<25} PID:{s['pid']}")
            print(f"            └─ {s['notlar']}")
    else:
        print("  ✓ Şüpheli süreç bulunamadı.")
    print(f"  {len(sonuc)} süreç tarandı, {len(supheli)} şüpheli.\n  {'='*50}")

def _cli_baslangic():
    print(_banner()); print(f"  BAŞLANGIÇ PROGRAMLARI\n  {'='*50}")
    bs=BaslangicTarayici(); sonuc=bs.tara()
    for s in sonuc:
        isaret="⚠" if s["risk"]>=20 else " "
        print(f"  {isaret} {s['ad']:<25} [{s['tur']}]")
    print(f"  {len(sonuc)} program bulundu.\n  {'='*50}")

def _cli_disk():
    print(_banner()); print(f"  DİSK ANALİZİ\n  {'='*50}")
    dt=DiskTemizleyici(); sonuc=dt.analiz(); toplam=0
    for kat,d in sonuc.items():
        print(f"  {kat:<28} {d['boyut_mb']:>8.1f} MB  ({d['dosya']} dosya)")
        toplam+=d["boyut_mb"]
    print(f"  {'-'*50}\n  Toplam temizlenebilir: {toplam:.0f} MB\n  {'='*50}")

def _cli_ag_izle(saniye=10):
    print(_banner()); print(f"  AĞ TRAFİK İZLEME ({saniye}sn)\n  {'='*50}")
    am=AgTrafikMonitor(); sonuc=am.tara()
    for s in sonuc[:30]:
        isaret="⚠" if s["risk"]>=40 else " "
        print(f"  {isaret} {s['ad']:<22} {s['baglanti']} bağlantı → {s.get('uzak_ip','—')[:30]}")
    print(f"  {len(sonuc)} program ağ kullanıyor.\n  {'='*50}")

def _cli_cve():
    print(_banner()); print(f"  GÜNCEL KRİTİK CVE'LER\n  {'='*50}")
    ist=SaatlikIstihbarat(AIYonetici())
    print("  NVD'den çekiliyor...")
    cveler=ist._cve_cek()
    for c in cveler[:15]:
        isaret="⚠ KRİTİK" if c["kritik"] else "  yüksek"
        print(f"  {isaret} {c['id']:<18} CVSS {c['puan']}")
        print(f"            └─ {c['aciklama'][:70]}")
    print(f"  {len(cveler)} CVE bulundu.\n  {'='*50}")

def _cli_telefon():
    print(_banner()); print(f"  TELEFON TARAMA (ADB)\n  {'='*50}")
    adb=ADBTelefon()
    if not adb.var:
        print("  [!] adb.exe bulunamadı. platform-tools indir."); return
    bagli,mesaj=adb.cihaz_bagli_mi()
    if not bagli: print(f"  [!] {mesaj}"); return
    print("  Telefon taranıyor...")
    sonuc=adb.tara()
    for grup,etiket in [("kritik","🔴 KRİTİK"),("oyun_uygulama","🟢 OYUN/UYG"),("dusuk","🟡 DÜŞÜK")]:
        print(f"\n  {etiket} ({len(sonuc[grup])}):")
        for paket,acik in sonuc[grup][:20]: print(f"    {paket} — {acik}")
    print(f"  {'='*50}")

def _cli_rapor():
    print(_banner()); print(f"  GÜVENLİK RAPORU ÜRETİLİYOR\n  {'='*50}")
    siber=SiberMotor(); av=AntivirusVT()
    rap=RaporMotoru(siber,av)
    dosya=rap.txt_rapor()
    print(f"  ✓ Rapor oluşturuldu: {dosya}\n  {'='*50}")

def _cli_calistir(argv)->bool:
    """CLI komutu işler. GUI başlatılacaksa False döner."""
    if len(argv)<2: return False
    k=argv[1].lower()
    ikinci=argv[2] if len(argv)>2 else None
    if k in ("--yardim","--help","-h","yardim"): _cli_yardim()
    elif k in ("--surum","--version","-v","surum"): print(f"{SURUM_AD} (sürüm {SURUM}) — {platform.system()}")
    elif k in ("--durum","durum","--status"): _cli_durum()
    elif k in ("--tara","tara","--scan"):
        if not ikinci: print("  [HATA] Kullanım: --tara <klasör/dosya yolu>"); return True
        _cli_tara(ikinci)
    elif k in ("--tara-hizli","--quickscan"): _cli_tara_hizli()
    elif k in ("--ram-tara","--memscan"): _cli_ram_tara()
    elif k in ("--skor","--score"): _cli_skor()
    elif k in ("--islemler","--processes"): _cli_islemler()
    elif k in ("--baslangic","--startup"): _cli_baslangic()
    elif k in ("--disk-analiz","--disk"): _cli_disk()
    elif k in ("--ag-izle","--netwatch"): _cli_ag_izle(int(ikinci) if ikinci and ikinci.isdigit() else 10)
    elif k in ("--cve",): _cli_cve()
    elif k in ("--telefon-tara","--phone"): _cli_telefon()
    elif k in ("--rapor","--report"): _cli_rapor()
    else: return False  # bilinmeyen -> GUI
    return True

def _kendini_kur():
    """Gömülü kurulum: gerekli paketleri yükler, .env şablonu oluşturur.
    Kullanım: python gembercore_v3.py --kur"""
    print("="*52)
    print("  GEMBERCORE V3.0 — Gömülü Kurulum")
    print("="*52)
    paketler=["customtkinter","psutil","requests","groq","python-dotenv","scikit-learn",
        "cryptography","watchdog","scapy","pefile","yara-python","pystray","pillow",
        "rarfile","py7zr"]
    print(f"\n[1/2] {len(paketler)} paket kuruluyor (birkaç dakika sürebilir)...\n")
    import subprocess as _sp
    # Önce normal, olmazsa --break-system-packages ile dene
    for komut in ([sys.executable,"-m","pip","install","--upgrade"]+paketler,
                  [sys.executable,"-m","pip","install","--break-system-packages","--upgrade"]+paketler):
        try:
            r=_sp.run(komut,timeout=600)
            if r.returncode==0: break
        except Exception as e:
            print(f"  (deneme başarısız: {e})")
    # .env şablonu
    try: kok=os.path.dirname(os.path.abspath(__file__))
    except: kok=os.getcwd()
    env_yol=os.path.join(kok,".env")
    if not os.path.exists(env_yol):
        with open(env_yol,"w",encoding="utf-8") as f:
            f.write("# GEMBERCORE V3.0 — API anahtarları (hangisi varsa doldur)\n"
                "GROQ_API_KEY=\nOPENAI_API_KEY=\nDEEPSEEK_API_KEY=\nGEMINI_API_KEY=\n"
                "OPENROUTER_API_KEY=\nVIRUSTOTAL_KEY=\nABUSEIPDB_KEY=\n")
        print(f"\n[2/2] .env şablonu oluşturuldu: {env_yol}")
    else:
        print(f"\n[2/2] .env zaten var, korundu")
    print("\n" + "="*52)
    print("  KURULUM TAMAMLANDI!")
    print("  1) .env dosyasına API anahtarlarını yaz")
    print("  2) Çalıştır:  python gembercore_v3.py")
    print("     (Gerçek koruma için yönetici olarak çalıştır)")
    print("="*52)

def _konsol_gizle():
    """GUI modunda arka plan konsol penceresini gizler (PyInstaller --console ile derlenmişse)."""
    if platform.system()=="Windows":
        try:
            import ctypes
            ctypes.windll.user32.ShowWindow(
                ctypes.windll.kernel32.GetConsoleWindow(),0)
        except: pass

if __name__=="__main__":
    # Kurulum modu
    if len(sys.argv)>1 and sys.argv[1] in ("--kur","--install","--setup","kur"):
        _kendini_kur(); sys.exit(0)
    # CLI (terminal) modu — bir komut verildiyse GUI açma
    if len(sys.argv)>1:
        if _cli_calistir(sys.argv): sys.exit(0)
    # GUI modu — konsolı gizle (exe olarak çalışınca siyah pencere çıkmasın)
    _konsol_gizle()
    print(_banner())
    print(f"            Sürüm {SURUM} · {platform.system()} · GUI başlatılıyor")
    print(f"            Terminal komutları için:  python gembercore_v3.py --yardim\n")
    if not GUI_VAR:
        print("  [!] Grafik arayüz kütüphaneleri yüklü değil (tkinter/customtkinter).")
        print("      Terminal komutlarını kullanabilirsin:  python gembercore_v3.py --yardim")
        print("      GUI için:  python gembercore_v3.py --kur\n")
        sys.exit(1)
    if not yonetici_mi():
        print("  [i] Normal kullanıcı modu. Gerçek firewall ve scapy için yönetici olarak çalıştır.\n")
    GembercoreGUI()
