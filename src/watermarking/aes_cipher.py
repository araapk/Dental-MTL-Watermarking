# Modul kriptografi simetris AES-128 mode CTR untuk enkripsi metadata RME pasien.

import sys
import json
from pathlib import Path

from Crypto.Cipher import AES

sys.path.append(str(Path(__file__).resolve().parent.parent))
import config

# Nonce konstan 8-byte mode CTR untuk konsistensi enkripsi dan dekripsi
AES_NONCE = b'DentalNonce1234'
DEFAULT_AES_KEY = getattr(config, 'aes_key', b'DentalAES128Key!')

SEPARATOR = "=" * 60


# Bangkitkan template metadata RME pasien yang konsisten sesuai ukuran payload (bit)
def build_consistent_metadata(
    payload_bits,
    nama="Bpk. Supriyanto",
    rm="RM-924810",
    jk="L",
    usia=45,
    faskes="RSGM Nala Husada",
    poli="Konservasi Gigi (Sp.KG)",
    dx="Evaluasi OPG Digital",
    dpjp="drg. Hafara Firdausi, Sp.KG",
    keluhan="Ngilu gigi geraham saat minum dingin",
    tindakan="Pemeriksaan Radiograf Panoramik Digital",
    nik="3578012345670001",
    alamat="Surabaya, Jawa Timur",
    alergi="Tidak ada",
    temuan_opg="Evaluasi kontinuitas alveolar dan mahkota gigi",
    resep="Kontrol klinis berkala",
    catatan="Pemeriksaan skrining berkala"
):
    target_bytes = payload_bits // 8

    if payload_bits == 64:
        # 8 Byte: Sesuai kapasitas minimal, hanya menyimpan Nama Pasien (8 karakter)
        nama_clean = str(nama).strip() or "Pasien"
        return nama_clean.ljust(8, " ")[:8].encode("utf-8")

    elif payload_bits == 256:
        # 32 Byte: Memuat Nama, Nomor RM, Jenis Kelamin, dan Usia Pasien
        nama_clean = str(nama).strip()[:9]
        rm_clean = str(rm).strip()[:8]
        text_str = f"Nama:{nama_clean}|RM:{rm_clean}|{jk}|U:{usia}".ljust(32, " ")[:32]
        return text_str.encode("utf-8")

    elif payload_bits == 1024:
        # 128 Byte: Format JSON RME Dasar (Nama, RM, JK, Usia, Faskes, Poli, Diagnosis Awal)
        data = {
            "nama": str(nama),
            "rm": str(rm),
            "jk": str(jk),
            "usia": int(usia) if str(usia).isdigit() else str(usia),
            "faskes": str(faskes),
            "poli": str(poli),
            "dx": str(dx),
        }
        raw_json = json.dumps(data, ensure_ascii=False)
        return raw_json.encode("utf-8").ljust(128, b" ")[:128]

    elif payload_bits == 2048:
        # 256 Byte: Format JSON RME Lanjutan (+ DPJP, Keluhan Utama, dan Rencana Tindakan)
        data = {
            "nama": str(nama),
            "rm": str(rm),
            "jk": str(jk),
            "usia": int(usia) if str(usia).isdigit() else str(usia),
            "faskes": str(faskes),
            "poli": str(poli),
            "dx": str(dx),
            "dpjp": str(dpjp),
            "keluhan": str(keluhan),
            "tindakan": str(tindakan),
        }
        raw_json = json.dumps(data, ensure_ascii=False)
        return raw_json.encode("utf-8").ljust(256, b" ")[:256]

    elif payload_bits == 4096:
        # 512 Byte: Format JSON RME Lengkap (+ NIK, Alamat, Alergi, Temuan OPG, Resep, Catatan)
        data = {
            "nama": str(nama),
            "rm": str(rm),
            "jk": str(jk),
            "usia": int(usia) if str(usia).isdigit() else str(usia),
            "faskes": str(faskes),
            "poli": str(poli),
            "dx": str(dx),
            "dpjp": str(dpjp),
            "keluhan": str(keluhan),
            "tindakan": str(tindakan),
            "nik": str(nik),
            "alamat": str(alamat),
            "alergi": str(alergi),
            "temuan_opg": str(temuan_opg),
            "resep": str(resep),
            "catatan": str(catatan),
        }
        raw_json = json.dumps(data, ensure_ascii=False)
        return raw_json.encode("utf-8").ljust(512, b" ")[:512]

    else:
        # 8192 Bit+: Format JSON RME Terpadu Standar SatuSehat Kemenkes RI
        data = {
            "nama": str(nama),
            "rm": str(rm),
            "jk": str(jk),
            "usia": int(usia) if str(usia).isdigit() else str(usia),
            "faskes": str(faskes),
            "poli": str(poli),
            "dx": str(dx),
            "dpjp": str(dpjp),
            "keluhan": str(keluhan),
            "tindakan": str(tindakan),
            "nik": str(nik),
            "alamat": str(alamat),
            "alergi": str(alergi),
            "temuan_opg": str(temuan_opg),
            "resep": str(resep),
            "catatan": str(catatan),
            "standar": "SatuSehat Kemenkes RI",
        }
        raw_json = json.dumps(data, ensure_ascii=False)
        return raw_json.encode("utf-8").ljust(target_bytes, b" ")[:target_bytes]


# Dictionary referensi cepat untuk unit test default
METADATA_TEMPLATES = {
    64: build_consistent_metadata(64),
    256: build_consistent_metadata(256),
    1024: build_consistent_metadata(1024),
    2048: build_consistent_metadata(2048),
    4096: build_consistent_metadata(4096),
    8192: build_consistent_metadata(8192),
}


# Konversi data bytes menjadi daftar bit (0 dan 1)
def bytes_to_bits(data):
    return [(b >> i) & 1 for b in data for i in range(7, -1, -1)]


# Konversi daftar bit menjadi objek bytes
def bits_to_bytes(bits):
    result = []
    for i in range(0, len(bits), 8):
        val = 0
        for bit in bits[i:i + 8]:
            val = (val << 1) | bit
        result.append(val)
    return bytes(result)


# Siapkan plaintext RME dengan ukuran byte sesuai kapasitas payload_bits
def prepare_plaintext(payload_bits, custom_text=None, nama=None, rm=None, jk=None, usia=None, **extra_fields):
    target_bytes = payload_bits // 8

    if custom_text is not None and len(str(custom_text).strip()) > 0:
        if isinstance(custom_text, bytes):
            raw = custom_text
        else:
            raw = str(custom_text).encode('utf-8')
        return raw.ljust(target_bytes, b' ')[:target_bytes]

    # Gunakan generator konsisten sesuai kapasitas tier payload
    nama_val = nama if nama else "Bpk. Supriyanto"
    rm_val = rm if rm else "RM-924810"
    jk_val = jk if jk else "L"
    usia_val = usia if usia else 45
    return build_consistent_metadata(
        payload_bits,
        nama=nama_val,
        rm=rm_val,
        jk=jk_val,
        usia=usia_val,
        **extra_fields,
    )


# Enkripsi plaintext metadata RME menggunakan AES-128 CTR menjadi bitstream
def encrypt_payload(payload_bits=64, custom_text=None, nama=None, rm=None, jk=None, usia=None, key=None, **extra_fields):
    if key is None:
        key = getattr(config, 'aes_key', DEFAULT_AES_KEY)
    plaintext = prepare_plaintext(payload_bits, custom_text, nama=nama, rm=rm, jk=jk, usia=usia, **extra_fields)
    cipher = AES.new(key, AES.MODE_CTR, nonce=AES_NONCE)
    ciphertext = cipher.encrypt(plaintext)
    return bytes_to_bits(ciphertext), ciphertext, plaintext


# Dekripsi bitstream ciphertext kembali menjadi teks metadata RME asli
def decrypt_payload(bits, key=None):
    if key is None:
        key = getattr(config, 'aes_key', DEFAULT_AES_KEY)
    cipher = AES.new(key, AES.MODE_CTR, nonce=AES_NONCE)
    return cipher.decrypt(bits_to_bytes(bits)).decode('utf-8', errors='ignore')


# =============================================================================
# Self-Test
# =============================================================================

if __name__ == "__main__":
    print("\n" + "=" * 82)
    print("UJI MODUL ENKRIPSI AES-128 CTR WATERMARK DENGAN TEMPLATE KONSISTEN")
    print("=" * 82)
    print(f"{'Payload':<10} | {'Byte':<6} | {'Ada Nama':<10} | {'Ada RM':<8} | {'Status':<10} | {'Cuplikan Plaintext'}")
    print("-" * 82)

    for p_size in config.payload_sizes:
        bits, ct, pt = encrypt_payload(p_size, nama="Rafika AZ", rm="RM-924810", jk="P", usia=21)
        recovered = decrypt_payload(bits)
        assert recovered == pt.decode('utf-8'), f"Gagal dekripsi untuk {p_size} bit!"

        text_content = recovered.strip()
        has_nama = ("nama" in text_content.lower()) or ("rafika" in text_content.lower())
        has_rm = "rm" in text_content.lower()
        preview = text_content[:26].replace("\n", " ") + "..."

        print(f"{f'{p_size} bit':<10} | {p_size // 8:<6} | {str(has_nama):<10} | {str(has_rm):<8} | {'Lossless':<10} | {preview}")

    print("=" * 82)
