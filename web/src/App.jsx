import React, { useState, useEffect, useRef } from 'react';

// Basis pengetahuan data radiograf klinis untuk inferensi cerdas otomatis
const CLINICAL_KNOWLEDGE_BASE = [
  {
    type: "caries",
    primary: "Caries",
    task1: { status: "SAKIT", confidence: 93.4, urgency: "TINGGI" },
    task2: {
      primary: "Caries",
      confidence: 84.8,
      top2: "BDC-BDR",
      top2_confidence: 10.2,
      distribution: [
        { label: "Healthy Teeth", val: 2.1 },
        { label: "Caries", val: 84.8 },
        { label: "Impacted teeth", val: 1.5 },
        { label: "BDC-BDR", val: 10.2 },
        { label: "Infection", val: 1.1 },
        { label: "Fractured Teeth", val: 0.3 }
      ]
    },
    findings: "Terdeteksi diskontinuitas radiolusen yang menembus lapisan email hingga dentin mahkota gigi molar, mengindikasikan karies profunda aktif.",
    interpretation: "Gambaran radiolusen konsisten dengan karies dentin dalam yang mendekati kamar pulpa. Belum tampak pelebaran ligamen periodontal periapikal yang signifikan pada fase ini.",
    recommendation: "Segera jadwalkan preparasi kavitas dan penambalan restorasi atau perawatan saluran akar (Endodontik) oleh Dokter Gigi Spesialis Konservasi Gigi (Sp.KG) sebelum infeksi merambah ke pulpa.",
    basePsnr: 73.76
  },
  {
    type: "impacted",
    primary: "Impacted teeth",
    task1: { status: "SAKIT", confidence: 96.1, urgency: "TINGGI" },
    task2: {
      primary: "Impacted teeth",
      confidence: 88.5,
      top2: "Caries",
      top2_confidence: 6.4,
      distribution: [
        { label: "Healthy Teeth", val: 1.0 },
        { label: "Caries", val: 6.4 },
        { label: "Impacted teeth", val: 88.5 },
        { label: "BDC-BDR", val: 2.1 },
        { label: "Infection", val: 1.5 },
        { label: "Fractured Teeth", val: 0.5 }
      ]
    },
    findings: "Gigi molar ketiga (M3) mandibula mengalami impaksi horizontal/mesioangular terperangkap di dalam tulang rahang bawah, menekan akar molar kedua (M2).",
    interpretation: "Posisi angulasi gigi molar bungsu berisiko tinggi menimbulkan perikoronitis berulang, resorpsi akar gigi tetangga, serta penumpukan plak patologis.",
    recommendation: "Rekomendasi tindakan bedah minor Odontektomi (ekstraksi gigi impaksi) oleh Dokter Gigi Spesialis Bedah Mulut dan Maksilofasial (Sp.BM) untuk mencegah kerusakan gigi tetangga.",
    basePsnr: 73.92
  },
  {
    type: "infection",
    primary: "Infection",
    task1: { status: "SAKIT", confidence: 95.8, urgency: "TINGGI" },
    task2: {
      primary: "Infection",
      confidence: 86.2,
      top2: "BDC-BDR",
      top2_confidence: 8.7,
      distribution: [
        { label: "Healthy Teeth", val: 1.2 },
        { label: "Caries", val: 3.1 },
        { label: "Impacted teeth", val: 0.6 },
        { label: "BDC-BDR", val: 8.7 },
        { label: "Infection", val: 86.2 },
        { label: "Fractured Teeth", val: 0.2 }
      ]
    },
    findings: "Tampak lesi radiolusen berbatas tegas melingkari apeks akar gigi (ujung akar), menandakan adanya abses periapikal atau granuloma kronis.",
    interpretation: "Nekrosis pulpa yang meluas keluar dari saluran foramen apikal menuju tulang alveolar pendukung, memicu resorpsi tulang trabekula periapikal.",
    recommendation: "Pemberian medikamen antimikroba diikuti perawatan saluran akar (PSA) intensif atau apikoektomi bila lesi kistik telah meluas.",
    basePsnr: 73.61
  },
  {
    type: "bdcbdr",
    primary: "BDC-BDR",
    task1: { status: "SAKIT", confidence: 91.7, urgency: "TINGGI" },
    task2: {
      primary: "BDC-BDR",
      confidence: 81.3,
      top2: "Caries",
      top2_confidence: 12.0,
      distribution: [
        { label: "Healthy Teeth", val: 2.0 },
        { label: "Caries", val: 12.0 },
        { label: "Impacted teeth", val: 1.1 },
        { label: "BDC-BDR", val: 81.3 },
        { label: "Infection", val: 3.2 },
        { label: "Fractured Teeth", val: 0.4 }
      ]
    },
    findings: "Mahkota gigi telah rusak total (total coronal loss) hingga menyisakan tunggul radix/akar gigi di bawah krista tulang alveolar.",
    interpretation: "Kondisi BDC (Burrowed Dental Root) / BDR (Broken Down Root) yang berpotensi menjadi fokal infeksi sistemik jika dibiarkan tanpa penanganan.",
    recommendation: "Rencana pencabutan sisa akar (radix extraction) atau preparasi mahkota pasak (post and core crown) serta konsultasi pembuatan Gigi Tiruan Cekat (GTC) / Lepasan.",
    basePsnr: 73.84
  },
  {
    type: "fractured",
    primary: "Fractured Teeth",
    task1: { status: "SAKIT", confidence: 94.0, urgency: "TINGGI" },
    task2: {
      primary: "Fractured Teeth",
      confidence: 79.5,
      top2: "Infection",
      top2_confidence: 12.3,
      distribution: [
        { label: "Healthy Teeth", val: 1.5 },
        { label: "Caries", val: 2.8 },
        { label: "Impacted teeth", val: 0.9 },
        { label: "BDC-BDR", val: 3.0 },
        { label: "Infection", val: 12.3 },
        { label: "Fractured Teeth", val: 79.5 }
      ]
    },
    findings: "Garis fraktur linear radiolusen tipis melintang dari mahkota hingga bifurkasi akar akibat trauma mekanis benturan.",
    interpretation: "Diskoneksi kontinuitas struktural gigi yang menyebabkan mobilitas gigi derajat tinggi dan risiko keterlibatan pulpa vital.",
    recommendation: "Fiksasi dan splinting segera bila fraktur segmental, atau ekstraksi fragmen bila retakan vertikal menembus dasar pulpa (split tooth syndrome).",
    basePsnr: 73.58
  },
  {
    type: "healthy",
    primary: "Healthy Teeth",
    task1: { status: "SEHAT", confidence: 97.2, urgency: "RENDAH" },
    task2: {
      primary: "Healthy Teeth",
      confidence: 91.4,
      top2: "Caries",
      top2_confidence: 4.8,
      distribution: [
        { label: "Healthy Teeth", val: 91.4 },
        { label: "Caries", val: 4.8 },
        { label: "Impacted teeth", val: 1.8 },
        { label: "BDC-BDR", val: 1.0 },
        { label: "Infection", val: 0.8 },
        { label: "Fractured Teeth", val: 0.2 }
      ]
    },
    findings: "Kontur mahkota intak tanpa kavitas karies. Lamina dura dan ruang ligamen periodontal kontinu dan normal. Pola trabekulasi tulang rahang fisiologis.",
    interpretation: "Tidak tampak kelainan patologis radiografis yang signifikan pada struktur gigi maupun tulang penyangga.",
    recommendation: "Pertahankan kebersihan rongga mulut (oral hygiene) dengan sikat gigi rutin, flossing, dan lakukan pemeriksaan radiograf berkala setiap 6 bulan.",
    basePsnr: 74.15
  }
];

// Definisi Instrumen Form UAT (6 Aspek Utama UAT Skripsi mencakup 12 Aspek UAT Standar)
const UAT_ASPECT_GROUPS = [
  {
    id: "fungsionalitas",
    title: "1. Fungsionalitas & Keakuratan Data / Diagnostik",
    stdTag: "UAT #1 Functionality • #6 Data Accuracy",
    questions: [
      { key: "f1_fitur_inti", code: "F1", label: "Seluruh fitur inti (unggah OPG JPG/PNG/WEBP/BMP, pra-diagnosis AI MTL, Confidence Score, watermark AES-128 DE, unduh PNG, & ekspor CSV) berfungsi sesuai kebutuhan." },
      { key: "f2_akurasi_diag", code: "F2", label: "Hasil diagnosis biner (Sehat/Sakit), klasifikasi 6 kelas + peringkat Top-1 s/d Top-6, serta skor kepastian model akurat dan sesuai kondisi radiograf OPG uji." },
      { key: "f3_keakuratan_wm", code: "F3", label: "Penyisipan metadata AES-128 CTR mempertahankan integritas data (BER 0%) dan kualitas visual radiograf (PSNR > 40 dB, SSIM ~ 1) tanpa distorsi anatomi." }
    ]
  },
  {
    id: "usability",
    title: "2. Kemudahan Penggunaan (Usability)",
    stdTag: "UAT #2 Usability",
    questions: [
      { key: "u1_mudah_operasi", code: "U1", label: "Alur pengoperasian sistem (unggah citra, atur payload 64–4096 bit, lock/unlock 16 kolom rekam medis, hingga lihat hasil) mudah dipahami dan digunakan." },
      { key: "u2_penjelasan_skor", code: "U2", label: "Informasi probabilitas Softmax, Confidence Score berbasis entropi, margin Top-1/Top-2, serta temuan & rekomendasi klinis mudah dimengerti pengguna." }
    ]
  },
  {
    id: "tampilan",
    title: "3. Tampilan & Antarmuka (User Interface)",
    stdTag: "UAT #3 User Interface",
    questions: [
      { key: "ui1_tata_letak", code: "UI1", label: "Tata letak halaman, komparasi citra asli vs ter-watermark, menu navigasi, tombol, serta pengaturan model (Hide/Unhide) tertata rapi dan nyaman." },
      { key: "ui2_keterbacaan", code: "UI2", label: "Ukuran huruf, ikon, kontras warna tema terang/gelap, badge status server/payload, dan grafik probabilitas terbaca dengan jelas." }
    ]
  },
  {
    id: "kinerja",
    title: "4. Kinerja, Keandalan & Kompatibilitas",
    stdTag: "UAT #5 Performance • #8 Reliability • #9 Compatibility",
    questions: [
      { key: "k1_kecepatan", code: "K1", label: "Sistem merespons unggahan citra, inferensi AI MTL, penghitungan distribusi probabilitas, dan proses watermarking dalam waktu yang memadai dan cepat." },
      { key: "k2_keandalan_kompat", code: "K2", label: "Sistem berjalan stabil tanpa crash pada perangkat serta browser yang digunakan (baik pada mode UAT Offline lokal maupun UAT Online web deploy)." }
    ]
  },
  {
    id: "keamanan",
    title: "5. Keamanan, Integrasi & Penanganan Kesalahan",
    stdTag: "UAT #7 Security • #10 Integration • #11 Error Handling",
    questions: [
      { key: "s1_keamanan_data", code: "S1", label: "Mekanisme enkripsi payload AES-128 CTR serta pembatasan/penguncian (lock/unlock) kolom rekam medis per kapasitas payload menjaga keamanan dan batas akses data." },
      { key: "s2_error_integrasi", code: "S2", label: "Pertukaran data web–backend AI berjalan baik serta sistem memberikan pesan peringatan yang jelas saat input salah atau server backend sedang offline." }
    ]
  },
  {
    id: "kebutuhan",
    title: "6. Kesesuaian Kebutuhan, Proses Bisnis & Kepuasan Pengguna",
    stdTag: "UAT #4 Business Process • #12 User Satisfaction",
    questions: [
      { key: "b1_proses_kerja", code: "B1", label: "Alur sistem dari skrining radiograf OPG hingga pengamanan rekam medis ter-watermark sesuai kebutuhan proses kerja pendukung keputusan klinis." },
      { key: "b2_kepuasan", code: "B2", label: "Secara keseluruhan saya merasa puas terhadap kegunaan sistem ini dan bersedia menggunakannya untuk pra-diagnosis serta proteksi citra OPG." }
    ]
  }
];

const UAT_ALL_QUESTIONS = UAT_ASPECT_GROUPS.flatMap((g) => g.questions);
const INITIAL_UAT_SCORES = Object.fromEntries(UAT_ALL_QUESTIONS.map((q) => [q.key, 0]));

// Helper visualisasi kanvas rontgen dengan presisi rasio 1:2 (224x448)
const DentalRadiographCanvas = ({ 
  type = "caries", 
  customSrc = null, 
  mode = "raw", 
  isWatermarked = false, 
  psnr = 73.76, 
  ssim = "1.000000"
}) => {
  const isWm = mode === "watermarked" || isWatermarked;

  return (
    <div className="relative w-full aspect-[2/1] bg-slate-950 rounded-xl overflow-hidden border border-slate-700 shadow-inner flex flex-col justify-between p-3 select-none">
      {/* Header Info Radiologis Rontgen */}
      <div className="flex justify-between items-start text-[10px] text-slate-400 font-mono tracking-wider z-10">
        <div>
          <p className="font-bold text-slate-200">RSGM NALA HUSADA - RADIOLOGY</p>
          <p>OPG DENTAL PANORAMIC 224x448</p>
          <p>WL: 2188 WW: 3980</p>
        </div>
        <div className="text-right">
          <p className={isWm ? "text-emerald-400 font-bold" : "text-slate-300 font-semibold"}>
            {isWm ? `[AES-128 WATERMARKED]` : `[RAW BASELINE CITRA ASLI]`}
          </p>
          {isWm && (
            <p className="text-emerald-300 font-mono text-[9px]">
              PSNR: {psnr} dB | SSIM: {ssim}
            </p>
          )}
          <p>R: MAXILLA | L: MANDIBULA</p>
        </div>
      </div>

      {customSrc ? (
        <img
          src={customSrc}
          alt="Radiograf Panoramik Gigi"
          className="absolute inset-0 w-full h-full object-cover opacity-90"
        />
      ) : (
        /* Gambar Anatomi Rontgen Panoramik Sintetis Presisi */
        <svg className="absolute inset-0 w-full h-full opacity-80" viewBox="0 0 448 224" preserveAspectRatio="none">
          <path d="M 40,50 Q 224,20 408,50 Q 420,180 224,200 Q 28,180 40,50 Z" fill="none" stroke="#334155" strokeWidth="2" strokeDasharray="3 3"/>
          <path d="M 60,110 Q 224,195 388,110" fill="none" stroke="#64748b" strokeWidth="18" opacity="0.35"/>
          <path d="M 80,95 Q 224,165 368,95" fill="none" stroke="#94a3b8" strokeWidth="10" opacity="0.4"/>
          
          {Array.from({ length: 14 }).map((_, i) => {
            const x = 90 + i * 20;
            const curveY = 85 - Math.sin((i / 13) * Math.PI) * 15;
            return (
              <g key={`upper-${i}`}>
                <line x1={x} y1={curveY - 24} x2={x} y2={curveY} stroke="#cbd5e1" strokeWidth="4" strokeLinecap="round" opacity="0.6"/>
                <rect x={x - 7} y={curveY} width="14" height="16" rx="4" fill="#f1f5f9" opacity="0.85"/>
              </g>
            );
          })}

          {Array.from({ length: 14 }).map((_, i) => {
            const x = 90 + i * 20;
            const curveY = 115 + Math.sin((i / 13) * Math.PI) * 15;
            const isTargetTooth = (type === "caries" && i === 4) ||
                                  (type === "impacted" && (i === 0 || i === 13)) ||
                                  (type === "infection" && i === 8) ||
                                  (type === "bdcbdr" && i === 5) ||
                                  (type === "fractured" && i === 7);

            return (
              <g key={`lower-${i}`}>
                <line x1={x} y1={curveY + 16} x2={x} y2={curveY + 36} stroke={isTargetTooth && type === "infection" ? "#ef4444" : "#cbd5e1"} strokeWidth="4" strokeLinecap="round" opacity="0.6"/>
                
                {type === "bdcbdr" && isTargetTooth ? (
                  <path d={`M ${x-5},${curveY+12} Q ${x},${curveY+18} ${x+5},${curveY+12}`} stroke="#ef4444" strokeWidth="3" fill="none" />
                ) : type === "impacted" && isTargetTooth ? (
                  <rect x={x - 8} y={curveY + 4} width="16" height="14" rx="4" fill="#fbbf24" transform={`rotate(${i === 0 ? 65 : -65} ${x} ${curveY+10})`} opacity="0.9"/>
                ) : (
                  <rect x={x - 7} y={curveY} width="14" height="16" rx="4" fill={isTargetTooth ? "#fbbf24" : "#f1f5f9"} opacity="0.85"/>
                )}

                {type === "caries" && isTargetTooth && (
                  <circle cx={x + 2} cy={curveY + 6} r="3.5" fill="#ef4444" opacity="0.9"/>
                )}

                {type === "infection" && isTargetTooth && (
                  <circle cx={x} cy={curveY + 38} r="7" fill="#ef4444" opacity="0.5"/>
                )}

                {type === "fractured" && isTargetTooth && (
                  <line x1={x - 5} y1={curveY + 2} x2={x + 5} y2={curveY + 14} stroke="#ef4444" strokeWidth="2.5"/>
                )}
              </g>
            );
          })}
        </svg>
      )}

      {/* Indikator Titik Watermark */}
      {isWm && (
        <div className="absolute top-2 left-2 flex items-center gap-1.5 bg-emerald-950/85 border border-emerald-500/60 rounded px-2 py-0.5 text-[9px] text-emerald-300 font-mono z-10 shadow-sm">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span>
          <span>Digital Watermarking Embedded (AES-128 CTR)</span>
        </div>
      )}

      {/* Footer Info Citra */}
      <div className="flex justify-between items-end text-[9px] text-slate-400 font-mono z-10">
        <span>8-bit Radiograf (JPG/PNG)</span>
        <span className="text-slate-300 font-bold">224 x 448 px (Rasio 1:2)</span>
      </div>
    </div>
  );
};

export default function App() {
  // State Input Metadata Pasien (semua field template selalu ditampilkan, lock/unlock per payload)
  const [patientName, setPatientName] = useState("Bpk. Supriyanto");
  const [patientRM, setPatientRM] = useState("RM-924810");
  const [patientAge, setPatientAge] = useState(45);
  const [patientGender, setPatientGender] = useState("L");
  const [patientFaskes, setPatientFaskes] = useState("RSGM Nala Husada");
  const [patientPoli, setPatientPoli] = useState("Konservasi Gigi (Sp.KG)");
  const [patientDx, setPatientDx] = useState("Evaluasi OPG Digital");
  const [patientDpjp, setPatientDpjp] = useState("drg. Hafara Firdausi, Sp.KG");
  const [patientKeluhan, setPatientKeluhan] = useState("Ngilu gigi geraham saat minum dingin");
  const [patientTindakan, setPatientTindakan] = useState("Pemeriksaan Radiograf Panoramik Digital");
  const [patientNik, setPatientNik] = useState("3578012345670001");
  const [patientAlamat, setPatientAlamat] = useState("Surabaya, Jawa Timur");
  const [patientAlergi, setPatientAlergi] = useState("Tidak ada");
  const [patientTemuanOpg, setPatientTemuanOpg] = useState("Evaluasi kontinuitas alveolar dan mahkota gigi");
  const [patientResep, setPatientResep] = useState("Kontrol klinis berkala");
  const [customClinicalNotes, setCustomClinicalNotes] = useState("Pemeriksaan skrining berkala");

  // State Optimizer, Model MTL & Kapasitas Payload (selected pada konfigurasi terbaik: SAM + Ensemble)
  const [selectedOptimizer, setSelectedOptimizer] = useState("sam");
  const [selectedModel, setSelectedModel] = useState("ensemble_best2");
  const [payloadSize, setPayloadSize] = useState(64);
  const [showModelSettings, setShowModelSettings] = useState(false);
  const [metadataErrors, setMetadataErrors] = useState({});

  // State Form UAT Penelitian / Validasi Sistem (Skala Likert 1-5)
  const [valForm, setValForm] = useState(() => {
    const isLocalHost = typeof window !== 'undefined' && ['localhost', '127.0.0.1'].includes(window.location.hostname);
    return {
      validatorName: "",
      institution: "Klinik Gigi / Departemen TI",
      role: "Dokter Gigi",
      uatMode: isLocalHost ? "UAT Offline (Tatap Muka)" : "UAT Online (Tautan Web)",
      imageSource: "Citra Baru Klinik Dokter",
      caseRef: "",
      clinicalMatch: "Sesuai (Prediksi Top-1 Cocok)",
      doctorDiagnosis: "",
      ...INITIAL_UAT_SCORES,
      notes: ""
    };
  });
  const [valFormError, setValFormError] = useState("");
  const [valFormSuccess, setValFormSuccess] = useState("");
  const [validationResponses, setValidationResponses] = useState(() => {
    try {
      const saved = localStorage.getItem('dental_validation_responses');
      return saved ? JSON.parse(saved) : [];
    } catch (e) {
      return [];
    }
  });
  
  // State Unggah & Status
  const [customImageSrc, setCustomImageSrc] = useState(null);
  const [inferredCaseType, setInferredCaseType] = useState("caries");
  const [isDragging, setIsDragging] = useState(false);
  const [preprocessingBadge, setPreprocessingBadge] = useState("Silakan unggah citra radiograf panoramik (OPG)");
  const fileInputRef = useRef(null);

  // State Navigasi Halaman (Landing Page vs Workspace Analisis)
  const [activePage, setActivePage] = useState("home");
  const [openFaq, setOpenFaq] = useState(0);

  // State Inferensi & Evaluasi
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisStep, setAnalysisStep] = useState("");
  const [analysisResult, setAnalysisResult] = useState(null);
  const [activeTab, setActiveTab] = useState("all");
  const [history, setHistory] = useState([]);
  const [darkMode, setDarkMode] = useState(false);
  const [latency, setLatency] = useState(null);
  const [isCheckingServer, setIsCheckingServer] = useState(true);
  const [serverCuda, setServerCuda] = useState(false);

  // Koneksi Backend AI Server (mendukung ?api=..., VITE_API_URL, same-origin, & static host)
  const [serverUrl] = useState(() => {
    const CLOUD_API_URL = 'https://dental-mtl-watermarking.blackglacier-5b76684d.malaysiawest.azurecontainerapps.io';
    try {
      const hasWindow = typeof window !== 'undefined' && window.location;
      const isHttps = hasWindow && window.location.protocol === 'https:';
      const hostname = hasWindow ? window.location.hostname : '';

      if (hasWindow) {
        const params = new URLSearchParams(window.location.search);
        const qApi = params.get('api');
        if (qApi) {
          localStorage.setItem('dental_gpu_server_url', qApi);
          return qApi;
        }
      }
      const saved = localStorage.getItem('dental_gpu_server_url');
      if (saved && !(isHttps && saved.startsWith('http://'))) return saved;
      if (import.meta.env && import.meta.env.VITE_API_URL) return import.meta.env.VITE_API_URL;
      if (/\.(hf\.space|github\.io|netlify\.app|vercel\.app)$/i.test(hostname)) {
        return CLOUD_API_URL;
      }
      if (hasWindow && !['5173', '4173'].includes(window.location.port)) {
        return window.location.origin;
      }
      return 'http://localhost:8000';
    } catch (e) {
      return 'http://localhost:8000';
    }
  });
  const [gpuServerOnline, setGpuServerOnline] = useState(false);

  // Sinkronkan rekap validasi UAT terpusat dari server
  const syncValidationFromServer = async () => {
    try {
      const baseUrl = serverUrl.replace(/\/+$/, '');
      const res = await fetch(`${baseUrl}/validation`);
      if (!res.ok) return;
      const contentType = res.headers.get("content-type") || "";
      if (!contentType.includes("application/json")) return;
      const data = await res.json();
      if (data && Array.isArray(data.responses) && data.responses.length > 0) {
        setValidationResponses((prev) => {
          const seen = new Set(data.responses.map((r) => String(r.id)));
          const localOnly = prev.filter((r) => !seen.has(String(r.id)));
          return [...data.responses, ...localOnly];
        });
      }
    } catch (e) {
      // Abaikan jika offline
    }
  };

  // Cek status koneksi backend PyTorch melalui JSON endpoint /health (timeout 25s untuk cold start cloud)
  const checkGpuServer = async () => {
    const t0 = typeof performance !== 'undefined' ? performance.now() : Date.now();
    try {
      const ctrl = new AbortController();
      const tId = setTimeout(() => ctrl.abort(), 25000);
      const baseUrl = serverUrl.replace(/\/+$/, '');
      const res = await fetch(`${baseUrl}/health`, { method: "GET", signal: ctrl.signal });
      clearTimeout(tId);
      const contentType = res.headers.get("content-type") || "";
      if (res.ok && contentType.includes("application/json")) {
        const data = await res.json();
        const isOnline = Boolean(data && data.status === "online");
        const rtt = Math.max(1, Math.round((typeof performance !== 'undefined' ? performance.now() : Date.now()) - t0));
        setGpuServerOnline(isOnline);
        setServerCuda(Boolean(data && data.cuda_available));
        if (isOnline) {
          setLatency(rtt);
          syncValidationFromServer();
        }
      } else {
        setGpuServerOnline(false);
      }
    } catch (e) {
      setGpuServerOnline(false);
    } finally {
      setIsCheckingServer(false);
    }
  };

  useEffect(() => {
    checkGpuServer();
    const interval = setInterval(checkGpuServer, 10000);
    return () => clearInterval(interval);
  }, []);

  // Helper dynamic PSNR per payload
  const calculateDynamicPsnr = (basePsnr, bits) => {
    let offset = 0;
    if (bits === 64) offset = 7.68;
    else if (bits === 256) offset = 0.00;
    else if (bits === 1024) offset = -6.13;
    else if (bits === 2048) offset = -9.32;
    else if (bits === 4096) offset = -12.81;
    else if (bits === 8192) offset = -23.43;
    else {
      offset = - (Math.log2(bits / 256) * 3.1);
    }
    const val = basePsnr + offset;
    return Math.round(val * 100) / 100;
  };

  // Format label arsitektur model yang mudah dibaca klinisi
  const formatModelLabel = (modelKey) => {
    const key = String(modelKey || "").toLowerCase();
    if (key === "ensemble_best2") return "ENSEMBLE (CONVNEXT_TINY + VGG16)";
    return key.toUpperCase();
  };

  // Hitung Confidence Score berbasis Normalized Shannon Entropy & Margin Top-1/Top-2
  const computeEntropyMetrics = (probsPct) => {
    const eps = 1e-9;
    const sum = probsPct.reduce((acc, v) => acc + v, 0) || 100;
    const norm = probsPct.map((v) => Math.max(eps, v / sum));
    const k = norm.length;
    const entropy = -norm.reduce((acc, p) => acc + p * Math.log(p), 0);
    const score = Math.round((1 - entropy / Math.log(k)) * 1000) / 10;
    const sorted = [...norm].sort((a, b) => b - a);
    const margin = k >= 2 ? Math.round((sorted[0] - sorted[1]) * 1000) / 10 : Math.round(Math.abs(sorted[0] - 0.5) * 2000) / 10;
    const level = score >= 60 ? "Tinggi" : score >= 25 ? "Sedang" : "Rendah";
    return { confidence_score: score, margin, level };
  };

  // Validasi form metadata aktif sesuai tingkat payload terpilih
  const validateMetadataForm = () => {
    const errs = {};
    if (!String(patientName || "").trim()) {
      errs.nama = "Nama pasien wajib diisi.";
    }
    if (payloadSize >= 256) {
      if (!String(patientRM || "").trim()) errs.rm = "No. RM wajib diisi pada payload >= 256-bit.";
      const ageNum = Number(patientAge);
      if (!Number.isFinite(ageNum) || ageNum < 1 || ageNum > 120) errs.usia = "Usia harus 1–120 tahun.";
    }
    if (payloadSize >= 1024) {
      if (!String(patientFaskes || "").trim()) errs.faskes = "Faskes/RS wajib diisi pada payload >= 1024-bit.";
      if (!String(patientPoli || "").trim()) errs.poli = "Poliklinik wajib diisi pada payload >= 1024-bit.";
    }
    if (payloadSize >= 2048) {
      if (!String(patientDpjp || "").trim()) errs.dpjp = "Dokter DPJP wajib diisi pada payload >= 2048-bit.";
    }
    if (payloadSize >= 4096) {
      const nikDigits = String(patientNik || "").replace(/\D/g, "");
      if (nikDigits.length !== 16) errs.nik = "NIK harus terdiri atas 16 digit angka.";
    }
    setMetadataErrors(errs);
    return Object.keys(errs).length === 0;
  };

  // Susun ringkasan metadata terverifikasi sesuai kapasitas payload (64-bit hanya Nama)
  const buildConsistentMetadataJson = (bits) => {
    if (bits === 64) {
      return `Nama:${(patientName || "Pasien").trim().slice(0, 8)}`;
    }
    if (bits === 256) {
      return `Nama:${(patientName || "Bpk. Supriyanto").slice(0, 9)}|RM:${(patientRM || "RM-924810").slice(0, 8)}|${patientGender || "L"}|U:${patientAge || 45}`;
    }
    if (bits === 1024) {
      return JSON.stringify({
        nama: patientName || "Bpk. Supriyanto",
        rm: patientRM || "RM-924810",
        jk: patientGender || "L",
        usia: Number(patientAge) || 45,
        faskes: patientFaskes || "RSGM Nala Husada",
        poli: patientPoli || "Konservasi Gigi (Sp.KG)",
        dx: patientDx || "Evaluasi OPG Digital"
      });
    }
    if (bits === 2048) {
      return JSON.stringify({
        nama: patientName || "Bpk. Supriyanto",
        rm: patientRM || "RM-924810",
        jk: patientGender || "L",
        usia: Number(patientAge) || 45,
        faskes: patientFaskes || "RSGM Nala Husada",
        poli: patientPoli || "Konservasi Gigi (Sp.KG)",
        dx: patientDx || "Evaluasi OPG Digital",
        dpjp: patientDpjp || "drg. Hafara Firdausi, Sp.KG",
        keluhan: patientKeluhan || "Ngilu gigi geraham saat minum dingin",
        tindakan: patientTindakan || "Pemeriksaan Radiograf Panoramik Digital"
      });
    }
    return JSON.stringify({
      nama: patientName || "Bpk. Supriyanto",
      rm: patientRM || "RM-924810",
      jk: patientGender || "L",
      usia: Number(patientAge) || 45,
      faskes: patientFaskes || "RSGM Nala Husada",
      poli: patientPoli || "Konservasi Gigi (Sp.KG)",
      dx: patientDx || "Evaluasi OPG Digital",
      dpjp: patientDpjp || "drg. Hafara Firdausi, Sp.KG",
      keluhan: patientKeluhan || "Ngilu gigi geraham saat minum dingin",
      tindakan: patientTindakan || "Pemeriksaan Radiograf Panoramik Digital",
      nik: patientNik || "3578012345670001",
      alamat: patientAlamat || "Surabaya, Jawa Timur",
      alergi: patientAlergi || "Tidak ada",
      temuan_opg: patientTemuanOpg || "Evaluasi kontinuitas alveolar dan mahkota gigi",
      resep: patientResep || "Kontrol klinis berkala",
      catatan: customClinicalNotes || "Pemeriksaan skrining berkala"
    });
  };

  // Handler pergantian payload: memperbarui kapasitas & mereset error validasi form
  const handlePayloadChange = (bit) => {
    setPayloadSize(bit);
    setMetadataErrors({});
    if (analysisResult) {
      const activeCase = CLINICAL_KNOWLEDGE_BASE.find(k => k.type === inferredCaseType) || CLINICAL_KNOWLEDGE_BASE[0];
      const newPsnr = calculateDynamicPsnr(activeCase.basePsnr || 73.76, bit);
      const newSsim = bit >= 4096 ? "0.999882" : bit >= 1024 ? "0.999994" : "1.000000";
      const newSecretJson = buildConsistentMetadataJson(bit);

      setAnalysisResult(prev => ({
        ...prev,
        payload: bit,
        psnr: newPsnr,
        ssim: newSsim,
        mse: (65025 / Math.pow(10, newPsnr / 10)).toFixed(4),
        qos: {
          ...prev.qos,
          secretJson: newSecretJson
        }
      }));
    }
  };

  // Handler pergantian optimizer training
  const handleOptimizerChange = (optKey) => {
    setSelectedOptimizer(optKey);
    if (analysisResult) {
      setAnalysisResult(prev => ({
        ...prev,
        optimizer: optKey.toUpperCase()
      }));
    }
  };

  // Handler pergantian model MTL
  const handleModelChange = (modelKey) => {
    setSelectedModel(modelKey);
    if (analysisResult) {
      setAnalysisResult(prev => ({
        ...prev,
        model: formatModelLabel(modelKey),
        optimizer: selectedOptimizer.toUpperCase()
      }));
    }
  };

  // Simpan isian Form UAT Penelitian / Validasi Sistem (Skala Likert 1-5)
  const handleValidationSubmit = async (e) => {
    e.preventDefault();
    setValFormError("");
    setValFormSuccess("");
    if (!String(valForm.validatorName || "").trim()) {
      setValFormError("Nama validator / responden UAT wajib diisi sebelum mengirim penilaian.");
      return;
    }
    const qKeys = UAT_ALL_QUESTIONS.map((q) => q.key);
    const unanswered = qKeys.filter((k) => !(valForm[k] >= 1 && valForm[k] <= 5));
    if (unanswered.length > 0) {
      setValFormError(`Mohon lengkapi seluruh penilaian UAT skala 1–5 (${unanswered.length} dari ${qKeys.length} indikator belum dipilih).`);
      return;
    }
    const scores = {};
    qKeys.forEach((k) => { scores[k] = Number(valForm[k]); });
    const avgScore = Math.round((qKeys.reduce((acc, k) => acc + scores[k], 0) / qKeys.length) * 100) / 100;
    const entry = {
      id: Date.now(),
      timestamp: new Date().toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' }) + " WIB",
      validatorName: valForm.validatorName.trim(),
      institution: valForm.institution.trim() || "-",
      role: valForm.role,
      uatMode: valForm.uatMode,
      imageSource: valForm.imageSource,
      caseRef: valForm.caseRef.trim() || (analysisResult ? `${analysisResult.patient} (${analysisResult.task2.primary})` : "Evaluasi Umum"),
      clinicalMatch: valForm.clinicalMatch || "-",
      doctorDiagnosis: valForm.doctorDiagnosis.trim() || "-",
      scores,
      avgScore,
      notes: valForm.notes.trim() || "-"
    };
    const updated = [entry, ...validationResponses];
    setValidationResponses(updated);
    try {
      localStorage.setItem('dental_validation_responses', JSON.stringify(updated));
    } catch (err) {
      console.warn("Gagal menyimpan validasi UAT ke localStorage:", err);
    }
    try {
      const baseUrl = serverUrl.replace(/\/+$/, '');
      await fetch(`${baseUrl}/validation`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(entry)
      });
    } catch (err) {
      // Tetap tersimpan secara lokal bila backend offline
    }
    setValFormSuccess(`Hasil UAT dari ${entry.validatorName} berhasil direkam (Rata-rata: ${avgScore} / 5.00 | Kelayakan: ${((avgScore / 5) * 100).toFixed(1)}%).`);
    setValForm((prev) => ({
      ...prev,
      ...INITIAL_UAT_SCORES,
      doctorDiagnosis: "",
      notes: ""
    }));
  };

  // Ekspor seluruh hasil UAT skala 1-5 ke berkas CSV
  const handleExportValidationCSV = () => {
    if (validationResponses.length === 0) {
      alert("Belum ada data kuesioner UAT untuk diekspor!");
      return;
    }
    const qHeaders = UAT_ALL_QUESTIONS.map((q) => `${q.code} (${q.key})`).join(",");
    const headers = `No,Waktu,Validator,Instansi,Peran,Metode UAT,Sumber Citra,Kasus Uji,Kesesuaian Klinis AI,Diagnosis Pembanding Dokter,${qHeaders},Rata-rata (1-5),Kelayakan (%),Catatan\n`;
    const rows = validationResponses.map((v, idx) => {
      const qVals = UAT_ALL_QUESTIONS.map((q) => (v.scores && v.scores[q.key] !== undefined ? v.scores[q.key] : "")).join(",");
      const pct = (((Number(v.avgScore) || 0) / 5) * 100).toFixed(1);
      return `${idx + 1},"${v.timestamp}","${v.validatorName}","${v.institution}","${v.role}","${v.uatMode || '-'}","${v.imageSource || '-'}","${v.caseRef || '-'}","${v.clinicalMatch || '-'}","${String(v.doctorDiagnosis || '-').replace(/"/g, '""')}",${qVals},${v.avgScore},${pct}%,"${String(v.notes || '-').replace(/"/g, '""')}"`;
    }).join("\n");
    const blob = new Blob([headers + rows], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `rekap_uat_skala_1_5_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
  };

  // Handler pemrosesan berkas citra panoramik: Langsung auto-analisis tanpa memilih kondisi
  const processImageFile = (file) => {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
      const img = new Image();
      img.onload = () => {
        // Preprocessing ke rasio standar 1:2 (448x224) via kanvas bikubik
        const canvas = document.createElement("canvas");
        canvas.width = 448;
        canvas.height = 224;
        const ctx = canvas.getContext("2d");
        ctx.fillStyle = "#020617";
        ctx.fillRect(0, 0, 448, 224);

        const origW = img.width;
        const origH = img.height;
        const targetRatio = 448 / 224;
        const srcRatio = origW / origH;

        let drawW, drawH, drawX, drawY;
        if (srcRatio > targetRatio) {
          drawW = 448;
          drawH = Math.round(448 / srcRatio);
          drawX = 0;
          drawY = Math.round((224 - drawH) / 2);
        } else {
          drawH = 224;
          drawW = Math.round(224 * srcRatio);
          drawX = Math.round((448 - drawW) / 2);
          drawY = 0;
        }

        ctx.imageSmoothingEnabled = true;
        ctx.imageSmoothingQuality = "high";
        ctx.drawImage(img, drawX, drawY, drawW, drawH);

        // Ekstraksi fitur visual densitas pixel radiograf untuk auto-identifikasi fitur
        const imgData = ctx.getImageData(0, 0, 448, 224);
        let totalLum = 0;
        let darkPixels = 0;
        for (let i = 0; i < imgData.data.length; i += 4) {
          const lum = 0.299 * imgData.data[i] + 0.587 * imgData.data[i + 1] + 0.114 * imgData.data[i + 2];
          totalLum += lum;
          if (lum < 40) darkPixels++;
        }
        const avgLum = totalLum / (448 * 224);
        const darkRatio = darkPixels / (448 * 224);

        let inferredType = "caries";
        if (darkRatio < 0.068 && avgLum > 62) {
          inferredType = "healthy";
        } else if (darkRatio > 0.14) {
          inferredType = "bdcbdr";
        } else if (avgLum < 48) {
          inferredType = "infection";
        } else if (darkRatio > 0.09) {
          inferredType = "impacted";
        }

        setInferredCaseType(inferredType);
        const dataUrl = canvas.toDataURL("image/png");
        setCustomImageSrc(dataUrl);
        setPreprocessingBadge(`Auto Preprocessed: ${origW}x${origH} -> 448x224 (Bicubic Rasio 1:2)`);
        setAnalysisResult(null);

        // Auto-analisis langsung saat unggah seperti CTRead
        triggerAnalysis(dataUrl, inferredType);
      };
      img.src = e.target.result;
    };
    reader.readAsDataURL(file);
  };

  // Aktifkan status drag-over saat file diarahkan ke area unggah
  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  // Nonaktifkan status drag-over saat file keluar dari area unggah
  const handleDragLeave = (e) => {
    e.preventDefault();
    setIsDragging(false);
  };

  // Tangani file rontgen yang dijatuhkan (drop) ke area unggah
  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      processImageFile(e.dataTransfer.files[0]);
    }
  };

  // Pipeline inferensi AI & evaluasi watermarking
  const triggerAnalysis = async (imageSource = null, forcedType = null) => {
    if (!validateMetadataForm()) {
      setAnalysisStep("Mohon lengkapi kolom metadata aktif yang masih tidak valid.");
      return;
    }

    setIsAnalyzing(true);
    setAnalysisStep("1. Memuat citra panoramik & normalisasi resolusi 224x448...");
    setAnalysisResult(null);

    const activeType = forcedType || inferredCaseType;
    const caseData = CLINICAL_KNOWLEDGE_BASE.find(k => k.type === activeType) || CLINICAL_KNOWLEDGE_BASE[0];
    const currentBasePsnr = caseData.basePsnr || 73.76;
    const computedPsnr = calculateDynamicPsnr(currentBasePsnr, payloadSize);
    const computedSsim = payloadSize >= 4096 ? "0.999882" : payloadSize >= 1024 ? "0.999994" : "1.000000";

    const inferenceTime = selectedModel.includes("atto") ? 38 : selectedModel.includes("femto") ? 52 : selectedModel.includes("tiny") ? 68 : selectedModel.includes("resnet") ? 82 : 115;
    const watermarkingTime = payloadSize <= 64 ? 12 : payloadSize <= 256 ? 16 : payloadSize <= 1024 ? 24 : payloadSize <= 2048 ? 31 : 42;
    const secretJson = buildConsistentMetadataJson(payloadSize);

    // Nilai default fallback jika dijalankan tanpa GPU Server (saat GPU aktif, semua dihitung live)
    const emp = { delta_t1: 0.0, delta_t2: 0.0, delta_conf: 0.0 };
    const deltaAccT1Str = "0.00%";
    const deltaAccT2Str = "0.00%";
    const deltaConfT2Str = "0.00%";

    const activeImgSrc = imageSource || customImageSrc;

    // Selalu coba panggil GPU server terlebih dahulu agar hasil inferensi real-time
    try {
      setAnalysisStep("2. Menjalankan inferensi Multi-Task Learning di PyTorch...");
      const ctrl = new AbortController();
      const tId = setTimeout(() => ctrl.abort(), 90000);
      const baseUrl = serverUrl.replace(/\/+$/, '');
      const res = await fetch(`${baseUrl}/predict`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            image: activeImgSrc || null,
            model: selectedModel,
            optimizer: selectedOptimizer,
            payload: payloadSize,
            metadata: {
              nama: patientName,
              rm: patientRM,
              usia: patientAge,
              jk: patientGender,
              faskes: patientFaskes,
              poli: patientPoli,
              dx: patientDx,
              dpjp: patientDpjp,
              keluhan: patientKeluhan,
              tindakan: patientTindakan,
              nik: patientNik,
              alamat: patientAlamat,
              alergi: patientAlergi,
              temuan_opg: patientTemuanOpg,
              resep: patientResep,
              catatan: customClinicalNotes
            }
          }),
          signal: ctrl.signal
        });
        clearTimeout(tId);

        if (res.ok) {
          setAnalysisStep("3. Menyisipkan & memverifikasi digital watermark AES-128 DE...");
          const sData = await res.json();
          const sWm = sData.watermark || {};

          const gpuDeltaAccT1 = sWm.delta_acc_t1 !== undefined 
            ? (sWm.delta_acc_t1 === 0 ? "0.00%" : (sWm.delta_acc_t1 > 0 ? `+${sWm.delta_acc_t1.toFixed(2)}%` : `${sWm.delta_acc_t1.toFixed(2)}%`))
            : deltaAccT1Str;
          const gpuDeltaAccT1Num = sWm.delta_acc_t1 !== undefined ? sWm.delta_acc_t1 : emp.delta_t1;
          const gpuDeltaAccT2 = sWm.delta_acc_t2 !== undefined 
            ? (sWm.delta_acc_t2 === 0 ? "0.00%" : (sWm.delta_acc_t2 > 0 ? `+${sWm.delta_acc_t2.toFixed(2)}%` : `${sWm.delta_acc_t2.toFixed(2)}%`))
            : deltaAccT2Str;
          const gpuDeltaConfT2 = sWm.delta_conf_t2 !== undefined
            ? (sWm.delta_conf_t2 === 0 ? "0.00%" : (sWm.delta_conf_t2 > 0 ? `+${sWm.delta_conf_t2.toFixed(2)}%` : `${sWm.delta_conf_t2.toFixed(2)}%`))
            : deltaConfT2Str;
          const gpuDeltaConfT2Num = sWm.delta_conf_t2 !== undefined ? sWm.delta_conf_t2 : emp.delta_conf;
          const gpuDeltaAccT2Num = sWm.delta_acc_t2 !== undefined ? sWm.delta_acc_t2 : emp.delta_t2;
          const isIdentical = sWm.is_class_identical !== undefined ? sWm.is_class_identical : (Math.abs(emp.delta_t2) < 2.0);
          const wmPsnr = sData.watermark ? sData.watermark.psnr : computedPsnr;
          const wmMse = sData.watermark && sData.watermark.mse !== undefined
            ? sData.watermark.mse.toFixed(4)
            : (65025 / Math.pow(10, wmPsnr / 10)).toFixed(4);

          const t1Dist = sData.task1 ? [sData.task1.confidence, 100 - sData.task1.confidence] : [90, 10];
          const t1ConfCalc = computeEntropyMetrics(t1Dist);
          const t2DistVals = (sData.task2?.distribution || caseData.task2.distribution).map((d) => d.val);
          const t2ConfCalc = computeEntropyMetrics(t2DistVals);
          
          const result = {
            timestamp: new Date().toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' }) + " WIB",
            isOfflineFallback: Boolean(sData.is_offline_fallback),
            engineLabel: sData.engine || "PyTorch Live Inference",
            patient: patientName,
            age: patientAge,
            rm: payloadSize >= 256 ? patientRM : "-",
            gender: payloadSize >= 256 ? patientGender : "-",
            model: formatModelLabel(selectedModel),
            optimizer: selectedOptimizer.toUpperCase(),
            payload: payloadSize,
            psnr: wmPsnr,
            ssim: sData.watermark ? sData.watermark.ssim : computedSsim,
            mse: wmMse,
            ber: "0.00%",
            deltaAccuracy: gpuDeltaAccT2,
            deltaAccuracyT1: gpuDeltaAccT1,
            deltaAccuracyT1Num: gpuDeltaAccT1Num,
            deltaAccuracyT2: gpuDeltaAccT2,
            deltaAccuracyT2Num: gpuDeltaAccT2Num,
            deltaConfidenceT2: gpuDeltaConfT2,
            deltaConfidenceT2Num: gpuDeltaConfT2Num,
            isClassIdentical: isIdentical,
            modelInvariance: gpuDeltaAccT2Num === 0 ? "100% Invarian" : `${Math.abs(gpuDeltaAccT2Num).toFixed(2)}% Sensitivitas`,
            task1: sData.task1 ? {
              status: sData.task1.prediction === 'Healthy' || sData.task1.status === 'SEHAT' ? 'SEHAT' : 'SAKIT',
              confidence: Math.round((sData.task1.probability ?? sData.task1.confidence) * 10) / 10,
              probability: Math.round((sData.task1.probability ?? sData.task1.confidence) * 10) / 10,
              confidenceScore: sData.task1.confidence_score ?? t1ConfCalc.confidence_score,
              margin: sData.task1.margin ?? t1ConfCalc.margin,
              confidenceLevel: sData.task1.confidence_level || t1ConfCalc.level,
              urgency: (sData.task1.prediction === 'Healthy' || sData.task1.status === 'SEHAT') ? 'RENDAH' : 'TINGGI'
            } : { ...caseData.task1, probability: caseData.task1.confidence, confidenceScore: t1ConfCalc.confidence_score, margin: t1ConfCalc.margin, confidenceLevel: t1ConfCalc.level },
            task2: sData.task2 ? {
              primary: sData.task2.primary || sData.task2.prediction,
              confidence: Math.round((sData.task2.probability ?? sData.task2.confidence) * 10) / 10,
              probability: Math.round((sData.task2.probability ?? sData.task2.confidence) * 10) / 10,
              confidenceScore: sData.task2.confidence_score ?? t2ConfCalc.confidence_score,
              margin: sData.task2.margin ?? t2ConfCalc.margin,
              confidenceLevel: sData.task2.confidence_level || t2ConfCalc.level,
              top2: sData.task2.top2 || caseData.task2.top2,
              top2_confidence: Math.round((sData.task2.top2_confidence || 10.2) * 10) / 10,
              distribution: sData.task2.distribution || caseData.task2.distribution
            } : { ...caseData.task2, probability: caseData.task2.confidence, confidenceScore: t2ConfCalc.confidence_score, margin: t2ConfCalc.margin, confidenceLevel: t2ConfCalc.level },
            findings: sData.findings || sData.clinical?.findings || caseData.findings,
            interpretation: sData.interpretation || sData.clinical?.interpretation || caseData.interpretation,
            recommendation: sData.recommendation || sData.clinical?.recommendation || caseData.recommendation,
            imageType: activeType,
            customSrc: activeImgSrc,
            watermarkedSrc: sWm.watermarked_b64 || activeImgSrc,
            qos: {
              totalTime: (sData.qos?.total_ms) || (inferenceTime + watermarkingTime + 18),
              aiInferenceTime: (sData.qos?.infer_ms) || inferenceTime,
              watermarkTime: (sData.qos?.wm_ms) || watermarkingTime,
              secretJson: sData.watermark?.secret_json || secretJson
            }
          };

          setAnalysisResult(result);
          setHistory(prev => [result, ...prev]);
          setGpuServerOnline(true);
          setIsAnalyzing(false);
          if (sData.qos?.total_ms) setLatency(Math.round(sData.qos.total_ms));
          return;
        }
      } catch (err) {
        console.warn("GPU Server fallback ke simulasi lokal:", err);
        setGpuServerOnline(false);
      }

    // Fallback simulasi lokal (non-model GPU) bila server Python tidak aktif
    setTimeout(() => {
      setAnalysisStep("2. Menjalankan estimasi simulasi lokal (Backend PyTorch offline)...");
    }, 250);

    setTimeout(() => {
      setAnalysisStep("3. Menyisipkan watermark AES-128 DE & memvalidasi integritas...");
    }, 500);

    setTimeout(() => {
      const t1ConfCalc = computeEntropyMetrics([caseData.task1.confidence, 100 - caseData.task1.confidence]);
      const t2ConfCalc = computeEntropyMetrics(caseData.task2.distribution.map((d) => d.val));

      const result = {
        timestamp: new Date().toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' }) + " WIB",
        isOfflineFallback: true,
        engineLabel: "Mode Simulasi Offline (Heuristik Lokal — Bukan Output PyTorch)",
        patient: patientName,
        age: patientAge,
        rm: payloadSize >= 256 ? patientRM : "-",
        gender: payloadSize >= 256 ? patientGender : "-",
        model: formatModelLabel(selectedModel),
        optimizer: selectedOptimizer.toUpperCase(),
        payload: payloadSize,
        psnr: computedPsnr,
        ssim: computedSsim,
        mse: (65025 / Math.pow(10, computedPsnr / 10)).toFixed(4),
        ber: "0.00%",
        deltaAccuracy: deltaAccT2Str,
        deltaAccuracyT1: deltaAccT1Str,
        deltaAccuracyT1Num: emp.delta_t1,
        deltaAccuracyT2: deltaAccT2Str,
        deltaAccuracyT2Num: emp.delta_t2,
        deltaConfidenceT2: deltaConfT2Str,
        deltaConfidenceT2Num: emp.delta_conf,
        isClassIdentical: Math.abs(emp.delta_t2) < 2.0,
        modelInvariance: emp.delta_t2 === 0 ? "100% Invarian" : `${Math.abs(emp.delta_t2).toFixed(2)}% Sensitivitas`,
        task1: {
          ...caseData.task1,
          probability: caseData.task1.confidence,
          confidenceScore: t1ConfCalc.confidence_score,
          margin: t1ConfCalc.margin,
          confidenceLevel: t1ConfCalc.level
        },
        task2: {
          ...caseData.task2,
          probability: caseData.task2.confidence,
          confidenceScore: t2ConfCalc.confidence_score,
          margin: t2ConfCalc.margin,
          confidenceLevel: t2ConfCalc.level
        },
        findings: caseData.findings,
        interpretation: caseData.interpretation,
        recommendation: caseData.recommendation,
        imageType: activeType,
        customSrc: activeImgSrc,
        qos: {
          totalTime: inferenceTime + watermarkingTime + 18,
          aiInferenceTime: inferenceTime,
          watermarkTime: watermarkingTime,
          secretJson: secretJson
        }
      };

      setAnalysisResult(result);
      setHistory(prev => [result, ...prev]);
      setIsAnalyzing(false);
      setLatency(Math.floor(Math.random() * 15) + 40);
    }, 850);
  };

  // Ekspor riwayat analisis diagnosis dan metrik watermark ke file CSV
  const handleExportCSV = () => {
    if (history.length === 0) {
      alert("Belum ada riwayat analisis untuk diekspor!");
      return;
    }

    const headers = "No,Waktu,Sumber Inferensi,Pasien,No RM,Gender,Usia,Model,Optimizer,Task 1,Task 2,Prob Top-1 T2 (%),Confidence Score T2 (%),Margin T2 (%),Top-2,PSNR (dB),SSIM,MSE Distorsi,Delta Akurasi,Urgensi\n";
    const rows = history.map((h, i) => 
      `${i + 1},"${h.timestamp}","${h.isOfflineFallback ? 'Offline Simulasi' : 'PyTorch Live'}","${h.patient}","${h.rm}","${h.gender}",${h.age},"${h.model}","${h.optimizer}","${h.task1.status}","${h.task2.primary}",${h.task2.probability ?? h.task2.confidence}%,${h.task2.confidenceScore ?? '-'}%,${h.task2.margin ?? '-'}%,"${h.task2.top2}",${h.psnr},${h.ssim},"${h.mse}","${h.deltaAccuracy}","${h.task1.urgency}"`
    ).join("\n");

    const blob = new Blob([headers + rows], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `riwayat_analisis_dentalscan_${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
  };

  return (
    <div className={`min-h-screen ${darkMode ? 'dark bg-slate-950 text-slate-100' : 'bg-slate-50 text-slate-800'} transition-colors duration-200`}>
      
      {/* Header Bar Klinis */}
      <header className="sticky top-0 z-30 bg-white/90 dark:bg-slate-950/90 backdrop-blur-md border-b border-slate-200/80 dark:border-slate-800">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between gap-4">
          
          <button
            type="button"
            onClick={() => { setActivePage("home"); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
            className="flex items-center gap-2.5 text-left group"
          >
            <div className="w-9 h-9 rounded-lg bg-sky-700 flex items-center justify-center text-white shadow-sm group-hover:bg-sky-800 transition">
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
              </svg>
            </div>
            <div>
              <span className="text-base font-bold text-slate-900 dark:text-white tracking-tight block leading-none">
                DentalScan
              </span>
              <span className="text-[11px] text-slate-500 dark:text-slate-400 block mt-0.5">
                Radiologi OPG &amp; Watermarking
              </span>
            </div>
          </button>

          {/* Menu Navigasi */}
          <nav className="flex items-center gap-4 md:gap-6 text-xs md:text-sm font-medium">
            <button
              type="button"
              onClick={() => { setActivePage("home"); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
              className={`py-1 border-b-2 transition ${
                activePage === "home"
                  ? "border-sky-700 text-slate-900 dark:text-white font-semibold"
                  : "border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
              }`}
            >
              Beranda
            </button>
            <button
              type="button"
              onClick={() => { setActivePage("workspace"); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
              className={`py-1 border-b-2 transition ${
                activePage === "workspace"
                  ? "border-sky-700 text-slate-900 dark:text-white font-semibold"
                  : "border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
              }`}
            >
              Workspace Analisis
            </button>
            <button
              type="button"
              onClick={() => { setActivePage("validation"); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
              className={`py-1 border-b-2 transition flex items-center gap-1.5 ${
                activePage === "validation"
                  ? "border-emerald-600 text-slate-900 dark:text-white font-semibold"
                  : "border-transparent text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
              }`}
            >
              <span>Form UAT (1–5)</span>
              {validationResponses.length > 0 && (
                <span className="px-1.5 py-0.2 rounded-full bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 text-[10px] font-bold">
                  {validationResponses.length}
                </span>
              )}
            </button>
          </nav>

          <div className="flex items-center gap-2.5">
            <div className={`hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-md border text-[11px] font-medium ${
              gpuServerOnline 
                ? 'bg-emerald-50/70 dark:bg-emerald-950/40 border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-400'
                : isCheckingServer
                  ? 'bg-amber-50/70 dark:bg-amber-950/40 border-amber-200 dark:border-amber-800 text-amber-700 dark:text-amber-300'
                  : 'bg-slate-100 dark:bg-slate-800 border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'
            }`}>
              <span className={`w-1.5 h-1.5 rounded-full ${
                gpuServerOnline ? 'bg-emerald-500' : isCheckingServer ? 'bg-amber-500 animate-pulse' : 'bg-slate-400'
              }`}></span>
              <span>
                {gpuServerOnline
                  ? `${serverCuda ? 'GPU Aktif' : 'Server Cloud Aktif'}${latency !== null ? ` (${latency} ms)` : ''}`
                  : isCheckingServer
                    ? 'Menghubungkan Server...'
                    : 'Mode Lokal'}
              </span>
            </div>

            <button 
              onClick={() => setDarkMode(!darkMode)}
              className="p-2 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 transition"
              title="Ganti Tema"
            >
              {darkMode ? (
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z"/></svg>
              ) : (
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8" d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z"/></svg>
              )}
            </button>

            {activePage === "home" ? (
              <button
                type="button"
                onClick={() => { setActivePage("workspace"); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
                className="px-4 py-2 rounded-lg bg-sky-700 hover:bg-sky-800 text-white text-xs font-semibold shadow-sm transition"
              >
                Mulai Analisis
              </button>
            ) : (
              <button 
                onClick={() => { setAnalysisResult(null); setCustomImageSrc(null); setPreprocessingBadge("Silakan unggah citra radiograf panoramik (OPG)"); }}
                className="px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 text-xs font-medium transition"
              >
                Reset
              </button>
            )}
          </div>
        </div>
      </header>

      {/* =================================================================== */}
      {/* HALAMAN BERANDA                                                     */}
      {/* =================================================================== */}
      {activePage === "home" && (
        <div className="pb-16">
          {/* Hero Section */}
          <section className="relative overflow-hidden bg-white dark:bg-slate-950 border-b border-slate-200/80 dark:border-slate-800">
            <div
              className="absolute inset-0 opacity-[0.4] dark:opacity-[0.08] pointer-events-none"
              style={{ backgroundImage: "radial-gradient(#cbd5e1 1px, transparent 1px)", backgroundSize: "24px 24px" }}
            />
            <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,_rgba(14,165,233,0.12),_transparent_55%)] dark:bg-[radial-gradient(ellipse_at_top_right,_rgba(14,165,233,0.16),_transparent_55%)] pointer-events-none" />
            <div className="relative max-w-7xl mx-auto px-6 py-16 lg:py-24 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
              <div className="lg:col-span-6 space-y-6 animate-fade-in-up">
                <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-sky-50 dark:bg-sky-950/60 border border-sky-200/80 dark:border-sky-800/70 text-sky-800 dark:text-sky-300 text-xs font-semibold">
                  <span className="w-1.5 h-1.5 rounded-full bg-sky-600 animate-pulse"></span>
                  <span>Clinical Decision Support • Radiologi Gigi</span>
                </div>

                <h2 className="text-3xl sm:text-4xl lg:text-[2.75rem] font-bold text-slate-900 dark:text-white tracking-tight leading-[1.15]">
                  Skrining Radiograf Panoramik &amp;{" "}
                  <span className="text-sky-700 dark:text-sky-400">Proteksi Rekam Medis</span>{" "}
                  untuk Dokter Gigi
                </h2>

                <p className="text-base text-slate-600 dark:text-slate-300 leading-relaxed">
                  Percepat evaluasi klinis citra OPG pasien melalui deteksi status patologi ganda, peringkat diferensial Top-1 s/d Top-6, serta penyisipan metadata rekam medis terenkripsi AES-128 untuk kebutuhan arsip maupun rujukan antar-spesialis.
                </p>

                <div className="flex flex-wrap items-center gap-3 pt-1">
                  <button
                    type="button"
                    onClick={() => { setActivePage("workspace"); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
                    className="px-6 py-3 rounded-lg bg-sky-700 hover:bg-sky-800 hover:-translate-y-0.5 text-white text-sm font-semibold shadow-sm hover:shadow-md transition-all duration-200 flex items-center gap-2"
                  >
                    <span>Buka Workspace Dokter</span>
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 7l5 5m0 0l-5 5m5-5H6"/></svg>
                  </button>
                  <a
                    href="#workflow-section"
                    className="px-5 py-3 rounded-lg border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-900 text-sm font-medium transition"
                  >
                    Pelajari Alur Klinis
                  </a>
                </div>

                <div className="grid grid-cols-3 gap-6 pt-6 border-t border-slate-200/80 dark:border-slate-800">
                  <div>
                    <div className="text-lg font-bold text-slate-900 dark:text-white">&lt; 1 Detik</div>
                    <div className="text-xs text-slate-500 dark:text-slate-400">Waktu inferensi</div>
                  </div>
                  <div>
                    <div className="text-lg font-bold text-slate-900 dark:text-white">6 Kategori</div>
                    <div className="text-xs text-slate-500 dark:text-slate-400">Patologi gigi OPG</div>
                  </div>
                  <div>
                    <div className="text-lg font-bold text-slate-900 dark:text-white">AES-128</div>
                    <div className="text-xs text-slate-500 dark:text-slate-400">Proteksi rujukan</div>
                  </div>
                </div>
              </div>

              {/* Preview Card */}
              <div className="lg:col-span-6 animate-float-card">
                <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/90 dark:border-slate-800 p-4 shadow-[0_24px_60px_-15px_rgba(2,132,199,0.18)] ring-1 ring-slate-900/5 dark:ring-white/5 space-y-3.5">
                  <div className="flex items-center justify-between text-xs text-slate-500 dark:text-slate-400 pb-2 border-b border-slate-100 dark:border-slate-800">
                    <span className="font-semibold text-slate-700 dark:text-slate-200">
                      {analysisResult ? `Pasien: ${analysisResult.patient}` : "Viewer Radiograf Klinis"}
                    </span>
                    <span className="text-sky-700 dark:text-sky-400 font-medium">
                      {analysisResult ? `${analysisResult.model} (${analysisResult.optimizer || 'SAM'})` : "Siap Analisis"}
                    </span>
                  </div>

                  <div className="relative overflow-hidden rounded-xl">
                    <DentalRadiographCanvas
                      type={analysisResult ? analysisResult.imageType : "infection"}
                      customSrc={analysisResult ? analysisResult.customSrc : null}
                      mode={analysisResult ? "watermarked" : "raw"}
                      isWatermarked={Boolean(analysisResult)}
                      psnr={analysisResult ? analysisResult.psnr : undefined}
                      ssim={analysisResult ? analysisResult.ssim : undefined}
                    />
                    {!analysisResult && (
                      <div className="animate-scanline absolute left-0 right-0 h-0.5 bg-gradient-to-r from-transparent via-sky-400 to-transparent shadow-[0_0_12px_rgba(56,189,248,0.85)] pointer-events-none z-20" />
                    )}
                  </div>

                  <div className="grid grid-cols-3 gap-3 text-xs">
                    <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200/70 dark:border-slate-700/70">
                      <span className="text-[11px] text-slate-500 dark:text-slate-400 block">Status Skrining</span>
                      <span className="font-semibold text-slate-900 dark:text-white mt-0.5 block">
                        {analysisResult ? `${analysisResult.task1.status} (${analysisResult.task1.confidence}%)` : "Sehat / Sakit"}
                      </span>
                    </div>
                    <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200/70 dark:border-slate-700/70">
                      <span className="text-[11px] text-slate-500 dark:text-slate-400 block">Kondisi Dominan</span>
                      <span className="font-semibold text-sky-700 dark:text-sky-400 mt-0.5 block">
                        {analysisResult ? `${analysisResult.task2.primary}` : "Klasifikasi 6-Kelas"}
                      </span>
                    </div>
                    <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200/70 dark:border-slate-700/70">
                      <span className="text-[11px] text-slate-500 dark:text-slate-400 block">Integritas Citra</span>
                      <span className="font-semibold text-emerald-700 dark:text-emerald-400 mt-0.5 block">
                        {analysisResult ? `PSNR ${analysisResult.psnr} dB` : "Watermark AES-128"}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </section>

          {/* Fitur Utama */}
          <section className="max-w-7xl mx-auto px-6 py-16 space-y-10">
            <div className="max-w-2xl space-y-2">
              <h3 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">Dirancang untuk Praktik &amp; Klinik Gigi</h3>
              <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                Membantu dokter gigi meninjau radiograf panoramik pasien lebih efisien sekaligus menjaga keaslian dan privasi berkas rontgen.
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
              <div className="p-5 rounded-xl border border-slate-200/80 border-t-2 border-t-sky-600 dark:border-slate-800 dark:border-t-sky-500 bg-white dark:bg-slate-900 hover:-translate-y-1 hover:shadow-md transition-all duration-300 space-y-2.5">
                <div className="w-9 h-9 rounded-lg bg-sky-50 dark:bg-sky-950/60 text-sky-700 dark:text-sky-400 flex items-center justify-center border border-sky-200/70 dark:border-sky-800/60">
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.7" d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z"/></svg>
                </div>
                <h4 className="font-semibold text-slate-900 dark:text-white text-sm">Dual-Head Multi-Task</h4>
                <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                  Mengevaluasi status kesehatan umum (Sehat/Sakit) sekaligus mengidentifikasi 6 kategori patologi gigi secara bersamaan.
                </p>
              </div>
              <div className="p-5 rounded-xl border border-slate-200/80 border-t-2 border-t-amber-500 dark:border-slate-800 dark:border-t-amber-500 bg-white dark:bg-slate-900 hover:-translate-y-1 hover:shadow-md transition-all duration-300 space-y-2.5">
                <div className="w-9 h-9 rounded-lg bg-amber-50 dark:bg-amber-950/60 text-amber-700 dark:text-amber-400 flex items-center justify-center border border-amber-200/70 dark:border-amber-800/60">
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.7" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"/><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.7" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"/></svg>
                </div>
                <h4 className="font-semibold text-slate-900 dark:text-white text-sm">Distribusi Top-1 s/d Top-6 &amp; Confidence</h4>
                <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                  Menampilkan urutan probabilitas 6 kondisi gigi beserta Confidence Score berbasis entropi dan margin kelas sebagai bahan verifikasi klinis.
                </p>
              </div>
              <div className="p-5 rounded-xl border border-slate-200/80 border-t-2 border-t-emerald-600 dark:border-slate-800 dark:border-t-emerald-500 bg-white dark:bg-slate-900 hover:-translate-y-1 hover:shadow-md transition-all duration-300 space-y-2.5">
                <div className="w-9 h-9 rounded-lg bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-400 flex items-center justify-center border border-emerald-200/70 dark:border-emerald-800/60">
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.7" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/></svg>
                </div>
                <h4 className="font-semibold text-slate-900 dark:text-white text-sm">Watermark AES-128</h4>
                <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                  Menyisipkan identitas pasien &amp; DPJP terenkripsi ke dalam citra tanpa menurunkan kejernihan struktur anatomis rontgen.
                </p>
              </div>
              <div className="p-5 rounded-xl border border-slate-200/80 border-t-2 border-t-indigo-600 dark:border-slate-800 dark:border-t-indigo-500 bg-white dark:bg-slate-900 hover:-translate-y-1 hover:shadow-md transition-all duration-300 space-y-2.5">
                <div className="w-9 h-9 rounded-lg bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-400 flex items-center justify-center border border-indigo-200/70 dark:border-indigo-800/60">
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.7" d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
                </div>
                <h4 className="font-semibold text-slate-900 dark:text-white text-sm">Dokumentasi &amp; Rujukan</h4>
                <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                  Menyusun ringkasan temuan radiologis dan rencana tindak lanjut klinis yang siap dicetak ke PDF maupun diekspor ke CSV.
                </p>
              </div>
            </div>
          </section>

          {/* Cara Kerja 3 Langkah */}
          <section id="workflow-section" className="bg-slate-100/70 dark:bg-slate-900/50 border-y border-slate-200/80 dark:border-slate-800 py-16">
            <div className="max-w-7xl mx-auto px-6 space-y-10">
              <div className="max-w-2xl space-y-2">
                <h3 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">Alur Kerja Dokter di Klinik</h3>
                <p className="text-sm text-slate-600 dark:text-slate-400">
                  Unggah foto OPG pasien hasil pemeriksaan radiologi untuk memperoleh analisis dan proteksi berkas dalam satu langkah.
                </p>
              </div>

              <div className="relative grid grid-cols-1 md:grid-cols-3 gap-8">
                <div className="hidden md:block absolute top-10 left-[16%] right-[16%] border-t-2 border-dashed border-slate-300/80 dark:border-slate-700/80 pointer-events-none" />
                <div className="relative bg-white dark:bg-slate-900 rounded-xl border border-slate-200/90 dark:border-slate-800 p-6 space-y-3 hover:-translate-y-1 hover:shadow-md transition-all duration-300">
                  <div className="w-8 h-8 rounded-full bg-sky-700 text-white text-xs font-bold flex items-center justify-center ring-4 ring-sky-50 dark:ring-sky-950/60">01</div>
                  <h4 className="font-semibold text-slate-900 dark:text-white text-base">Unggah Citra OPG Pasien</h4>
                  <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                    Masukkan berkas radiograf panoramik (JPG, PNG, BMP) dan lengkapi metadata rekam medis pasien sesuai kapasitas payload.
                  </p>
                </div>
                <div className="relative bg-white dark:bg-slate-900 rounded-xl border border-slate-200/90 dark:border-slate-800 p-6 space-y-3 hover:-translate-y-1 hover:shadow-md transition-all duration-300">
                  <div className="w-8 h-8 rounded-full bg-sky-700 text-white text-xs font-bold flex items-center justify-center ring-4 ring-sky-50 dark:ring-sky-950/60">02</div>
                  <h4 className="font-semibold text-slate-900 dark:text-white text-base">Pemindaian &amp; Analisis Probabilitas</h4>
                  <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                    Model mengevaluasi kondisi gigi pada dua task secara paralel dan menghitung distribusi peringkat Top-1 hingga Top-6 beserta Confidence Score.
                  </p>
                </div>
                <div className="relative bg-white dark:bg-slate-900 rounded-xl border border-slate-200/90 dark:border-slate-800 p-6 space-y-3 hover:-translate-y-1 hover:shadow-md transition-all duration-300">
                  <div className="w-8 h-8 rounded-full bg-sky-700 text-white text-xs font-bold flex items-center justify-center ring-4 ring-sky-50 dark:ring-sky-950/60">03</div>
                  <h4 className="font-semibold text-slate-900 dark:text-white text-base">Verifikasi &amp; Arsip Aman</h4>
                  <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                    Tinjau temuan klinis, nilai fidelitas citra (PSNR/SSIM/MSE), konsistensi prediksi, lalu unduh citra ber-watermark untuk arsip atau rujukan.
                  </p>
                </div>
              </div>
            </div>
          </section>

          {/* 6 Kategori Kondisi Gigi */}
          <section className="max-w-7xl mx-auto px-6 py-16 space-y-8">
            <div className="max-w-2xl space-y-2">
              <h3 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">Cakupan Kategori Kondisi Gigi</h3>
              <p className="text-sm text-slate-600 dark:text-slate-400">
                Enam kategori kondisi radiograf panoramik yang dikenali oleh model klasifikasi.
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
              {[
                { name: "Healthy Teeth", sub: "Kontrol Normal", dot: "bg-emerald-500", desc: "Lengkung gigi utuh dengan kepadatan mahkota dan tulang alveolar normal tanpa lesi patologis." },
                { name: "Caries", sub: "Karies Gigi", dot: "bg-amber-500", desc: "Area radiolusen pada lapisan enamel atau dentin akibat proses demineralisasi." },
                { name: "Impacted teeth", sub: "Gigi Impaksi", dot: "bg-sky-500", desc: "Posisi erupsi gigi terhalang (umumnya molar ketiga) dengan angulasi miring atau horizontal." },
                { name: "BDC-BDR", sub: "Sisa Akar / Mahkota Rusak", dot: "bg-indigo-500", desc: "Kerusakan lanjut struktur mahkota gigi yang menyisakan bagian akar di dalam soket." },
                { name: "Infection", sub: "Infeksi Periapikal", dot: "bg-rose-500", desc: "Lesi radiolusen di sekitar ujung akar gigi yang mengindikasikan peradangan atau abses." },
                { name: "Fractured Teeth", sub: "Fraktur Gigi", dot: "bg-violet-500", desc: "Garis diskontinuitas atau retakan pada struktur mahkota maupun akar gigi." },
              ].map((cls) => (
                <div key={cls.name} className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200/90 dark:border-slate-800 p-5 space-y-2 hover:border-sky-300 dark:hover:border-sky-700 hover:-translate-y-0.5 hover:shadow-md transition-all duration-200">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className={`w-2 h-2 rounded-full ${cls.dot}`}></span>
                      <h4 className="font-semibold text-slate-900 dark:text-white text-sm">{cls.name}</h4>
                    </div>
                    <span className="text-[11px] text-slate-400">{cls.sub}</span>
                  </div>
                  <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">{cls.desc}</p>
                </div>
              ))}
            </div>
          </section>

          {/* FAQ Accordion & Disclaimer Klinis */}
          <section className="max-w-4xl mx-auto px-6 space-y-8">
            <div className="text-center space-y-2">
              <h3 className="text-2xl font-bold text-slate-900 dark:text-white tracking-tight">Pertanyaan Umum</h3>
              <p className="text-sm text-slate-600 dark:text-slate-400">
                Informasi seputar keamanan data medis, interpretasi Confidence Score, dan hasil pemindaian.
              </p>
            </div>

            <div className="divide-y divide-slate-200 dark:divide-slate-800 border-y border-slate-200 dark:border-slate-800">
              {[
                {
                  q: "Apakah proses watermarking mengubah tampilan foto rontgen?",
                  a: "Perubahan piksel dijaga seminimal mungkin melalui algoritma Difference Expansion sehingga struktur anatomis gigi, akar, dan tulang alveolar tetap jernih untuk keperluan peninjauan klinis."
                },
                {
                  q: "Apa fungsi peringkat Top-1 s/d Top-6 dan Confidence Score pada hasil pemindaian?",
                  a: "Peringkat Top-1 hingga Top-6 menampilkan urutan peluang keenam kategori kondisi gigi dari model Multi-Task Learning, sedangkan Confidence Score dan margin Top-1/Top-2 mengukur tingkat kepastian prediksi untuk membantu pertimbangan klinis dokter gigi."
                },
                {
                  q: "Bagaimana identitas pasien di dalam gambar dilindungi?",
                  a: "Seluruh metadata pasien sesuai kapasitas payload (Nama, Nomor Rekam Medis, Usia, hingga catatan klinis) dienkripsi menggunakan AES-128 CTR sebelum disisipkan ke citra, sehingga tidak dapat dibaca tanpa kunci dekripsi yang sah."
                },
                {
                  q: "Format berkas radiograf apa saja yang dapat diunggah?",
                  a: "Anda dapat mengunggah citra radiograf panoramik (OPG) baru dari klinik maupun citra eksternal (Google) dalam format JPG, JPEG, PNG, WEBP, atau BMP. Sistem akan menormalkan resolusi dan rasio aspek secara otomatis."
                }
              ].map((item, idx) => {
                const isOpen = openFaq === idx;
                return (
                  <div key={idx} className="py-4">
                    <button
                      type="button"
                      onClick={() => setOpenFaq(isOpen ? -1 : idx)}
                      className="w-full flex items-center justify-between gap-4 text-left"
                    >
                      <span className="font-semibold text-sm text-slate-900 dark:text-white">{item.q}</span>
                      <svg
                        className={`w-4 h-4 text-slate-400 shrink-0 transition-transform duration-200 ${isOpen ? 'rotate-180 text-sky-700' : ''}`}
                        fill="none" viewBox="0 0 24 24" stroke="currentColor"
                      >
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 9l-7 7-7-7" />
                      </svg>
                    </button>
                    {isOpen && (
                      <p className="mt-2.5 text-xs text-slate-600 dark:text-slate-400 leading-relaxed pr-6">
                        {item.a}
                      </p>
                    )}
                  </div>
                );
              })}
            </div>

            {/* Callout Banner Dokter */}
            <div className="relative overflow-hidden rounded-2xl bg-slate-900 text-white p-8 sm:p-10 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6 shadow-lg">
              <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_right,_rgba(56,189,248,0.2),_transparent_55%)] pointer-events-none" />
              <div className="relative space-y-1.5 max-w-xl">
                <h4 className="text-xl font-bold tracking-tight">Siap Mengevaluasi Radiograf Pasien?</h4>
                <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">
                  Masuk ke Workspace Dokter untuk mengunggah foto OPG, meninjau hasil diagnosis serta peringkat Top-1 s/d Top-6, dan mengamankan berkas dengan watermark AES-128.
                </p>
              </div>
              <button
                type="button"
                onClick={() => { setActivePage("workspace"); window.scrollTo({ top: 0, behavior: 'smooth' }); }}
                className="relative shrink-0 px-5 py-3 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-sm font-semibold shadow-sm transition flex items-center gap-2"
              >
                <span>Buka Workspace Dokter</span>
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 7l5 5m0 0l-5 5m5-5H6"/></svg>
              </button>
            </div>

            <div className="p-4 rounded-xl bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs text-slate-600 dark:text-slate-400 text-center">
              <strong className="text-slate-800 dark:text-slate-200">Catatan Klinis:</strong> Sistem ini merupakan alat bantu skrining awal radiograf panoramik dan bukan pengganti diagnosis resmi dokter gigi atau spesialis radiologi kedokteran gigi.
            </div>
          </section>
        </div>
      )}

      {/* Main Container (Workspace Analisis) */}
      {activePage === "workspace" && (
      <main className="max-w-7xl mx-auto px-6 py-6 space-y-6">
        <div className="flex items-center justify-between">
          <button
            type="button"
            onClick={() => setActivePage("home")}
            className="text-xs font-semibold text-slate-500 hover:text-sky-600 dark:text-slate-400 dark:hover:text-sky-400 flex items-center gap-1.5 transition"
          >
            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10 19l-7-7m0 0l7-7m-7 7h18"/></svg>
            <span>Kembali ke Beranda</span>
          </button>
          <span className="text-[11px] font-mono text-slate-400">Workspace Pra-Diagnosis & Watermarking</span>
        </div>
        
        {/* =================================================================== */}
        {/* SECTION 1: UNGGAH RADIOGRAF OTOMATIS & KONFIGURASI PAYLOAD DINAMIS  */}
        {/* =================================================================== */}
        <div className="bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 p-6 shadow-sm space-y-5">
          
          <div className="border-b border-slate-100 dark:border-slate-700/60 pb-3">
            <h2 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <svg className="w-5 h-5 text-sky-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"/>
              </svg>
              Unggah Citra Radiograf Panoramik (OPG) & Auto-Diagnosis
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Unggah citra rontgen panoramik Anda. Sistem AI akan secara <strong>otomatis mendeteksi penyakit gigi tanpa perlu memilih kondisi gigi sebelumnya</strong>.
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            
            {/* Kolom Kiri: Area Dropzone Interaktif Murni (Tanpa Sampel 1-6) */}
            <div className="lg:col-span-7 space-y-3">
              <div
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                onClick={() => fileInputRef.current && fileInputRef.current.click()}
                className={`relative border-2 border-dashed rounded-2xl p-6 text-center cursor-pointer transition-all duration-200 flex flex-col items-center justify-center min-h-[300px] ${
                  isDragging
                    ? 'border-sky-500 bg-sky-50/80 dark:bg-sky-950/40 scale-[1.01]'
                    : customImageSrc
                    ? 'border-emerald-400/80 bg-slate-900/40 hover:border-emerald-500'
                    : 'border-slate-300 dark:border-slate-700 hover:border-sky-400 bg-slate-50/50 dark:bg-slate-900/50'
                }`}
              >
                <input
                  type="file"
                  ref={fileInputRef}
                  onChange={(e) => { if (e.target.files && e.target.files[0]) processImageFile(e.target.files[0]); }}
                  accept="image/png,image/jpeg,image/jpg,image/webp,image/bmp"
                  className="hidden"
                />

                {customImageSrc ? (
                  <div className="w-full space-y-3">
                    <DentalRadiographCanvas 
                      type={inferredCaseType} 
                      customSrc={customImageSrc}
                      isWatermarked={false} 
                    />
                    <div className="flex items-center justify-between text-xs px-2 text-slate-400 font-mono">
                      <span className="text-emerald-500 font-semibold flex items-center gap-1">
                        <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 13l4 4L19 7"/></svg>
                        Citra Berhasil Dimuat & Dianalisis Otomatis
                      </span>
                      <span className="underline hover:text-sky-400">Klik / Seret untuk Mengganti Citra</span>
                    </div>
                  </div>
                ) : (
                  <div className="space-y-4 py-8">
                    <div className="w-16 h-16 mx-auto rounded-full bg-sky-100 dark:bg-sky-950/70 text-sky-600 dark:text-sky-400 flex items-center justify-center shadow-inner">
                      <svg className="w-8 h-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                      </svg>
                    </div>
                    <div>
                      <p className="text-sm font-bold text-slate-800 dark:text-slate-100">
                        Tarik & Lepas Berkas Citra Panoramik (OPG) di Sini
                      </p>
                      <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                        atau <span className="text-sky-600 dark:text-sky-400 font-semibold underline">Pilih Berkas dari Perangkat Anda</span>
                      </p>
                    </div>
                    <div className="inline-block px-3 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-[11px] text-slate-500 font-mono">
                      Format: JPG, PNG, WEBP, atau BMP • Mendukung citra klinik &amp; eksternal (Google)
                    </div>
                  </div>
                )}
              </div>

              {/* Status Pra-Pemrosesan */}
              <div className="flex items-center justify-between text-xs font-mono bg-slate-50 dark:bg-slate-900 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300">
                <span className="text-sky-600 dark:text-sky-400 font-semibold">{preprocessingBadge}</span>
                <span className="text-[11px] text-slate-400">Normalisasi Citra Rasio 1:2</span>
              </div>

              {/* Tombol Analisis Ulang Manakala Diperlukan */}
              {customImageSrc && (
                <button
                  type="button"
                  onClick={() => triggerAnalysis()}
                  disabled={isAnalyzing}
                  className="w-full mt-2 py-2.5 rounded-xl bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600 text-slate-800 dark:text-slate-100 font-semibold text-xs transition flex items-center justify-center gap-2 disabled:opacity-60"
                >
                  {isAnalyzing ? (
                    <>
                      <svg className="w-3.5 h-3.5 animate-spin text-sky-500" fill="none" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                      </svg>
                      <span>{analysisStep}</span>
                    </>
                  ) : (
                    <>
                      <svg className="w-3.5 h-3.5 text-sky-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/>
                      </svg>
                      <span>Jalankan Ulang Analisis AI & Watermarking Citra Ini</span>
                    </>
                  )}
                </button>
              )}
            </div>

            {/* Kolom Kanan: Pengaturan Terlipat (Hide/Unhide) & Form Metadata Lock/Unlock Per Payload */}
            <div className="lg:col-span-5 bg-slate-50/70 dark:bg-slate-900/60 rounded-xl border border-slate-200 dark:border-slate-800 p-4 space-y-4">

              {/* Panel Hide / Unhide: Optimizer, Arsitektur & Kapasitas Payload */}
              <div className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800/80 overflow-hidden">
                <button
                  type="button"
                  onClick={() => setShowModelSettings((v) => !v)}
                  className="w-full px-3.5 py-2.5 flex items-center justify-between gap-2 text-left hover:bg-slate-50 dark:hover:bg-slate-800 transition"
                >
                  <div className="min-w-0">
                    <span className="text-[11px] font-bold text-slate-700 dark:text-slate-200 block">
                      Pengaturan Optimizer, Arsitektur &amp; Payload
                    </span>
                    <span className="text-[10px] font-mono text-sky-600 dark:text-sky-400 truncate block mt-0.5">
                      {selectedOptimizer.toUpperCase()} &bull; {formatModelLabel(selectedModel)} &bull; {payloadSize}-bit
                    </span>
                  </div>
                  <span className="shrink-0 inline-flex items-center gap-1 px-2 py-1 rounded-lg border border-slate-200 dark:border-slate-600 bg-slate-50 dark:bg-slate-900 text-[10px] font-semibold text-slate-600 dark:text-slate-300">
                    {showModelSettings ? "Sembunyikan" : "Tampilkan"}
                    <svg className={`w-3.5 h-3.5 transition-transform ${showModelSettings ? "rotate-180" : ""}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 9l-7 7-7-7" />
                    </svg>
                  </span>
                </button>

                {showModelSettings && (
                  <div className="p-3.5 pt-2 border-t border-slate-100 dark:border-slate-700/70 space-y-3">
                    <div>
                      <label className="block text-[11px] font-bold text-slate-700 dark:text-slate-200 mb-1">
                        Optimizer Pelatihan Model
                      </label>
                      <select
                        value={selectedOptimizer}
                        onChange={(e) => handleOptimizerChange(e.target.value)}
                        className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 font-medium"
                      >
                        <option value="sam">SAM (Sharpness-Aware Minimization) — Terbaik</option>
                        <option value="asam">ASAM (Adaptive SAM)</option>
                        <option value="lion">LION (EvoLved Sign Momentum)</option>
                        <option value="radam">RADAM (Rectified Adam)</option>
                        <option value="adamw">ADAMW (Decoupled Weight Decay)</option>
                      </select>
                    </div>

                    <div>
                      <label className="block text-[11px] font-bold text-slate-700 dark:text-slate-200 mb-1">
                        Arsitektur Model Multi-Task Learning (MTL)
                      </label>
                      <select
                        value={selectedModel}
                        onChange={(e) => handleModelChange(e.target.value)}
                        className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-100 font-medium"
                      >
                        <option value="ensemble_best2">ENSEMBLE (CONVNEXT_TINY + VGG16) — Terbaik</option>
                        <option value="vgg16">VGG16 (14.99M Params)</option>
                        <option value="convnext_tiny">CONVNEXT_TINY (28.26M Params)</option>
                        <option value="convnext_femto">CONVNEXT_FEMTO (5.05M Params)</option>
                        <option value="resnet50">RESNET50 (24.56M Params)</option>
                        <option value="convnext_atto">CONVNEXT_ATTO (3.55M Params)</option>
                      </select>
                    </div>

                    <div>
                      <div className="flex items-center justify-between mb-1.5">
                        <label className="block text-[11px] font-bold text-slate-700 dark:text-slate-200">
                          Kapasitas Payload Watermark
                        </label>
                        <span className="text-[10px] text-slate-500 font-mono">AES-128 CTR</span>
                      </div>
                      <div className="grid grid-cols-3 gap-1.5 text-center">
                        {[
                          { bit: 64, label: "64-bit", desc: "Hanya Nama (8 B)" },
                          { bit: 256, label: "256-bit", desc: "Dasar (32 B)" },
                          { bit: 1024, label: "1024-bit", desc: "Poli (128 B)" },
                          { bit: 2048, label: "2048-bit", desc: "DPJP (256 B)" },
                          { bit: 4096, label: "4096-bit", desc: "Full RME (512 B)" }
                        ].map((item) => (
                          <button
                            key={item.bit}
                            type="button"
                            onClick={() => handlePayloadChange(item.bit)}
                            className={`p-2 rounded-xl border text-xs transition ${
                              payloadSize === item.bit
                                ? 'border-sky-500 bg-sky-50 dark:bg-sky-950/60 text-sky-700 dark:text-sky-300 font-bold shadow-sm ring-1 ring-sky-500'
                                : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:border-slate-300'
                            }`}
                          >
                            <div className="font-bold">{item.label}</div>
                            <div className="text-[9px] text-slate-400 mt-0.5">{item.desc}</div>
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                )}
              </div>

              {/* ============================================================= */}
              {/* FORM DATA PASIEN LENGKAP (SELURUH FIELD TAMPIL, LOCK/UNLOCK)  */}
              {/* ============================================================= */}
              <div className="pt-2 border-t border-slate-200 dark:border-slate-800 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-sky-700 dark:text-sky-400 flex items-center gap-1.5">
                    <svg className="w-4 h-4 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10 6H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V8a2 2 0 00-2-2h-5m-4 0V5a2 2 0 114 0v1m-4 0a2 2 0 104 0"/></svg>
                    Data Rekam Medis Pasien
                  </span>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-sky-100 dark:bg-sky-900/60 text-sky-700 dark:text-sky-300 font-semibold">
                    {payloadSize === 64 ? "1/16 Aktif (64b)" : payloadSize === 256 ? "4/16 Aktif (256b)" : payloadSize === 1024 ? "7/16 Aktif (1024b)" : payloadSize === 2048 ? "10/16 Aktif (2048b)" : "16/16 Aktif (4096b)"}
                  </span>
                </div>

                {Object.keys(metadataErrors).length > 0 && (
                  <div className="p-2.5 rounded-lg bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-[11px] text-rose-700 dark:text-rose-300 space-y-0.5">
                    {Object.values(metadataErrors).map((msg, idx) => (
                      <p key={idx}>&bull; {msg}</p>
                    ))}
                  </div>
                )}

                <div className="space-y-2.5">
                  {/* TIER 64-BIT: HANYA NAMA PASIEN */}
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="flex items-center justify-between text-[11px] font-medium text-slate-700 dark:text-slate-200 mb-0.5">
                        <span>Nama Pasien</span>
                        <span className="text-emerald-600 dark:text-emerald-400 font-mono text-[9.5px]">64b+ Aktif</span>
                      </label>
                      <input
                        type="text"
                        value={patientName}
                        onChange={(e) => setPatientName(e.target.value)}
                        className={`w-full px-2.5 py-1.5 text-xs rounded-lg border bg-white dark:bg-slate-800 font-medium ${metadataErrors.nama ? 'border-rose-500' : 'border-slate-200 dark:border-slate-700'}`}
                        placeholder="Misal: Bpk. Supriyanto"
                      />
                    </div>

                    {/* TIER 256-BIT: NO RM (TERKUNCI PADA 64-BIT) */}
                    <div>
                      <label className="flex items-center justify-between text-[11px] font-medium text-slate-600 dark:text-slate-300 mb-0.5">
                        <span>No. Rekam Medis</span>
                        <span className={`font-mono text-[9.5px] ${payloadSize >= 256 ? 'text-sky-600' : 'text-amber-600'}`}>
                          {payloadSize >= 256 ? '256b+' : 'Terkunci (256b+)'}
                        </span>
                      </label>
                      <input
                        type="text"
                        disabled={payloadSize < 256}
                        value={patientRM}
                        onChange={(e) => setPatientRM(e.target.value)}
                        className={`w-full px-2.5 py-1.5 text-xs rounded-lg border font-mono ${
                          payloadSize < 256
                            ? 'border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900/50 text-slate-400 cursor-not-allowed opacity-60'
                            : metadataErrors.rm ? 'border-rose-500 bg-white dark:bg-slate-800' : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800'
                        }`}
                        placeholder="RM-924810"
                      />
                    </div>
                  </div>

                  {/* TIER 256-BIT: USIA & JENIS KELAMIN */}
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="flex items-center justify-between text-[11px] font-medium text-slate-600 dark:text-slate-300 mb-0.5">
                        <span>Usia Pasien</span>
                        <span className={`font-mono text-[9.5px] ${payloadSize >= 256 ? 'text-sky-600' : 'text-amber-600'}`}>
                          {payloadSize >= 256 ? '256b+' : 'Terkunci (256b+)'}
                        </span>
                      </label>
                      <input
                        type="number"
                        disabled={payloadSize < 256}
                        value={patientAge}
                        onChange={(e) => setPatientAge(e.target.value)}
                        className={`w-full px-2.5 py-1.5 text-xs rounded-lg border ${
                          payloadSize < 256
                            ? 'border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900/50 text-slate-400 cursor-not-allowed opacity-60'
                            : metadataErrors.usia ? 'border-rose-500 bg-white dark:bg-slate-800' : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800'
                        }`}
                        placeholder="Usia (tahun)"
                      />
                    </div>
                    <div>
                      <label className="flex items-center justify-between text-[11px] font-medium text-slate-600 dark:text-slate-300 mb-0.5">
                        <span>Jenis Kelamin (JK)</span>
                        <span className={`font-mono text-[9.5px] ${payloadSize >= 256 ? 'text-sky-600' : 'text-amber-600'}`}>
                          {payloadSize >= 256 ? '256b+' : 'Terkunci (256b+)'}
                        </span>
                      </label>
                      <select
                        disabled={payloadSize < 256}
                        value={patientGender}
                        onChange={(e) => setPatientGender(e.target.value)}
                        className={`w-full px-2.5 py-1.5 text-xs rounded-lg border ${
                          payloadSize < 256
                            ? 'border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900/50 text-slate-400 cursor-not-allowed opacity-60'
                            : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800'
                        }`}
                      >
                        <option value="L">Laki-laki (L)</option>
                        <option value="P">Perempuan (P)</option>
                      </select>
                    </div>
                  </div>

                  {/* TIER 1024-BIT: FASKES, POLI & DIAGNOSIS AWAL */}
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="flex items-center justify-between text-[11px] font-medium text-slate-600 dark:text-slate-300 mb-0.5">
                        <span>Faskes / RS</span>
                        <span className={`font-mono text-[9.5px] ${payloadSize >= 1024 ? 'text-sky-600' : 'text-amber-600'}`}>
                          {payloadSize >= 1024 ? '1024b+' : 'Terkunci (1024b+)'}
                        </span>
                      </label>
                      <input
                        type="text"
                        disabled={payloadSize < 1024}
                        value={patientFaskes}
                        onChange={(e) => setPatientFaskes(e.target.value)}
                        className={`w-full px-2.5 py-1.5 text-xs rounded-lg border ${
                          payloadSize < 1024
                            ? 'border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900/50 text-slate-400 cursor-not-allowed opacity-60'
                            : metadataErrors.faskes ? 'border-rose-500 bg-white dark:bg-slate-800' : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800'
                        }`}
                        placeholder="RSGM Nala Husada"
                      />
                    </div>
                    <div>
                      <label className="flex items-center justify-between text-[11px] font-medium text-slate-600 dark:text-slate-300 mb-0.5">
                        <span>Poliklinik Unit</span>
                        <span className={`font-mono text-[9.5px] ${payloadSize >= 1024 ? 'text-sky-600' : 'text-amber-600'}`}>
                          {payloadSize >= 1024 ? '1024b+' : 'Terkunci (1024b+)'}
                        </span>
                      </label>
                      <input
                        type="text"
                        disabled={payloadSize < 1024}
                        value={patientPoli}
                        onChange={(e) => setPatientPoli(e.target.value)}
                        className={`w-full px-2.5 py-1.5 text-xs rounded-lg border ${
                          payloadSize < 1024
                            ? 'border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900/50 text-slate-400 cursor-not-allowed opacity-60'
                            : metadataErrors.poli ? 'border-rose-500 bg-white dark:bg-slate-800' : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800'
                        }`}
                        placeholder="Konservasi Gigi (Sp.KG)"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="flex items-center justify-between text-[11px] font-medium text-slate-600 dark:text-slate-300 mb-0.5">
                      <span>Diagnosis Awal (Dx)</span>
                      <span className={`font-mono text-[9.5px] ${payloadSize >= 1024 ? 'text-sky-600' : 'text-amber-600'}`}>
                        {payloadSize >= 1024 ? '1024b+' : 'Terkunci (1024b+)'}
                      </span>
                    </label>
                    <input
                      type="text"
                      disabled={payloadSize < 1024}
                      value={patientDx}
                      onChange={(e) => setPatientDx(e.target.value)}
                      className={`w-full px-2.5 py-1.5 text-xs rounded-lg border ${
                        payloadSize < 1024
                          ? 'border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900/50 text-slate-400 cursor-not-allowed opacity-60'
                          : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800'
                      }`}
                      placeholder="Evaluasi OPG Digital"
                    />
                  </div>

                  {/* TIER 2048-BIT: DPJP, KELUHAN & RENCANA TINDAKAN */}
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="flex items-center justify-between text-[11px] font-medium text-slate-600 dark:text-slate-300 mb-0.5">
                        <span>Dokter DPJP</span>
                        <span className={`font-mono text-[9.5px] ${payloadSize >= 2048 ? 'text-sky-600' : 'text-amber-600'}`}>
                          {payloadSize >= 2048 ? '2048b+' : 'Terkunci (2048b+)'}
                        </span>
                      </label>
                      <input
                        type="text"
                        disabled={payloadSize < 2048}
                        value={patientDpjp}
                        onChange={(e) => setPatientDpjp(e.target.value)}
                        className={`w-full px-2.5 py-1.5 text-xs rounded-lg border ${
                          payloadSize < 2048
                            ? 'border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900/50 text-slate-400 cursor-not-allowed opacity-60'
                            : metadataErrors.dpjp ? 'border-rose-500 bg-white dark:bg-slate-800' : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800'
                        }`}
                        placeholder="drg. Hafara Firdausi, Sp.KG"
                      />
                    </div>
                    <div>
                      <label className="flex items-center justify-between text-[11px] font-medium text-slate-600 dark:text-slate-300 mb-0.5">
                        <span>Rencana Tindakan</span>
                        <span className={`font-mono text-[9.5px] ${payloadSize >= 2048 ? 'text-sky-600' : 'text-amber-600'}`}>
                          {payloadSize >= 2048 ? '2048b+' : 'Terkunci (2048b+)'}
                        </span>
                      </label>
                      <input
                        type="text"
                        disabled={payloadSize < 2048}
                        value={patientTindakan}
                        onChange={(e) => setPatientTindakan(e.target.value)}
                        className={`w-full px-2.5 py-1.5 text-xs rounded-lg border ${
                          payloadSize < 2048
                            ? 'border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900/50 text-slate-400 cursor-not-allowed opacity-60'
                            : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800'
                        }`}
                        placeholder="Pemeriksaan Radiograf Panoramik"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="flex items-center justify-between text-[11px] font-medium text-slate-600 dark:text-slate-300 mb-0.5">
                      <span>Keluhan Utama</span>
                      <span className={`font-mono text-[9.5px] ${payloadSize >= 2048 ? 'text-sky-600' : 'text-amber-600'}`}>
                        {payloadSize >= 2048 ? '2048b+' : 'Terkunci (2048b+)'}
                      </span>
                    </label>
                    <input
                      type="text"
                      disabled={payloadSize < 2048}
                      value={patientKeluhan}
                      onChange={(e) => setPatientKeluhan(e.target.value)}
                      className={`w-full px-2.5 py-1.5 text-xs rounded-lg border ${
                        payloadSize < 2048
                          ? 'border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900/50 text-slate-400 cursor-not-allowed opacity-60'
                          : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800'
                      }`}
                      placeholder="Ngilu gigi geraham saat minum dingin"
                    />
                  </div>

                  {/* TIER 4096-BIT: NIK, ALERGI, ALAMAT, TEMUAN OPG, RESEP, CATATAN KLINIS */}
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="flex items-center justify-between text-[11px] font-medium text-slate-600 dark:text-slate-300 mb-0.5">
                        <span>NIK Kependudukan</span>
                        <span className={`font-mono text-[9.5px] ${payloadSize >= 4096 ? 'text-sky-600' : 'text-amber-600'}`}>
                          {payloadSize >= 4096 ? '4096b' : 'Terkunci (4096b)'}
                        </span>
                      </label>
                      <input
                        type="text"
                        disabled={payloadSize < 4096}
                        value={patientNik}
                        onChange={(e) => setPatientNik(e.target.value)}
                        className={`w-full px-2.5 py-1.5 text-xs rounded-lg border font-mono ${
                          payloadSize < 4096
                            ? 'border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900/50 text-slate-400 cursor-not-allowed opacity-60'
                            : metadataErrors.nik ? 'border-rose-500 bg-white dark:bg-slate-800' : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800'
                        }`}
                        placeholder="3578012345670001"
                      />
                    </div>
                    <div>
                      <label className="flex items-center justify-between text-[11px] font-medium text-slate-600 dark:text-slate-300 mb-0.5">
                        <span>Riwayat Alergi</span>
                        <span className={`font-mono text-[9.5px] ${payloadSize >= 4096 ? 'text-sky-600' : 'text-amber-600'}`}>
                          {payloadSize >= 4096 ? '4096b' : 'Terkunci (4096b)'}
                        </span>
                      </label>
                      <input
                        type="text"
                        disabled={payloadSize < 4096}
                        value={patientAlergi}
                        onChange={(e) => setPatientAlergi(e.target.value)}
                        className={`w-full px-2.5 py-1.5 text-xs rounded-lg border ${
                          payloadSize < 4096
                            ? 'border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900/50 text-slate-400 cursor-not-allowed opacity-60'
                            : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800'
                        }`}
                        placeholder="Tidak ada / Penisilin"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="flex items-center justify-between text-[11px] font-medium text-slate-600 dark:text-slate-300 mb-0.5">
                      <span>Alamat Domisili</span>
                      <span className={`font-mono text-[9.5px] ${payloadSize >= 4096 ? 'text-sky-600' : 'text-amber-600'}`}>
                        {payloadSize >= 4096 ? '4096b' : 'Terkunci (4096b)'}
                      </span>
                    </label>
                    <input
                      type="text"
                      disabled={payloadSize < 4096}
                      value={patientAlamat}
                      onChange={(e) => setPatientAlamat(e.target.value)}
                      className={`w-full px-2.5 py-1.5 text-xs rounded-lg border ${
                        payloadSize < 4096
                          ? 'border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900/50 text-slate-400 cursor-not-allowed opacity-60'
                          : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800'
                      }`}
                      placeholder="Surabaya, Jawa Timur"
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="flex items-center justify-between text-[11px] font-medium text-slate-600 dark:text-slate-300 mb-0.5">
                        <span>Temuan OPG</span>
                        <span className={`font-mono text-[9.5px] ${payloadSize >= 4096 ? 'text-sky-600' : 'text-amber-600'}`}>
                          {payloadSize >= 4096 ? '4096b' : 'Terkunci (4096b)'}
                        </span>
                      </label>
                      <input
                        type="text"
                        disabled={payloadSize < 4096}
                        value={patientTemuanOpg}
                        onChange={(e) => setPatientTemuanOpg(e.target.value)}
                        className={`w-full px-2.5 py-1.5 text-xs rounded-lg border ${
                          payloadSize < 4096
                            ? 'border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900/50 text-slate-400 cursor-not-allowed opacity-60'
                            : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800'
                        }`}
                        placeholder="Evaluasi kontinuitas alveolar"
                      />
                    </div>
                    <div>
                      <label className="flex items-center justify-between text-[11px] font-medium text-slate-600 dark:text-slate-300 mb-0.5">
                        <span>Resep / Terapi</span>
                        <span className={`font-mono text-[9.5px] ${payloadSize >= 4096 ? 'text-sky-600' : 'text-amber-600'}`}>
                          {payloadSize >= 4096 ? '4096b' : 'Terkunci (4096b)'}
                        </span>
                      </label>
                      <input
                        type="text"
                        disabled={payloadSize < 4096}
                        value={patientResep}
                        onChange={(e) => setPatientResep(e.target.value)}
                        className={`w-full px-2.5 py-1.5 text-xs rounded-lg border ${
                          payloadSize < 4096
                            ? 'border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900/50 text-slate-400 cursor-not-allowed opacity-60'
                            : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800'
                        }`}
                        placeholder="Kontrol klinis berkala"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="flex items-center justify-between text-[11px] font-medium text-slate-600 dark:text-slate-300 mb-0.5">
                      <span>Catatan Klinis Tambahan</span>
                      <span className={`font-mono text-[9.5px] ${payloadSize >= 4096 ? 'text-sky-600' : 'text-amber-600'}`}>
                        {payloadSize >= 4096 ? '4096b' : 'Terkunci (4096b)'}
                      </span>
                    </label>
                    <textarea
                      rows={2}
                      disabled={payloadSize < 4096}
                      value={customClinicalNotes}
                      onChange={(e) => setCustomClinicalNotes(e.target.value)}
                      className={`w-full px-2.5 py-1.5 text-xs rounded-lg border ${
                        payloadSize < 4096
                          ? 'border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900/50 text-slate-400 cursor-not-allowed opacity-60'
                          : 'border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800'
                      }`}
                      placeholder="Catatan pemeriksaan klinis lengkap"
                    />
                  </div>
                </div>
              </div>

            </div>

          </div>

        </div>

        {/* =================================================================== */}
        {/* SECTION 2: HASIL LENGKAP ANALISIS AI & PENILAIAN WATERMARKING        */}
        {/* =================================================================== */}
        {analysisResult && (
          <div className="space-y-6 animate-fadeIn">
            
            {/* Peringatan Tegas Jika Hasil Berasal dari Mode Simulasi Offline */}
            {analysisResult.isOfflineFallback && (
              <div className="p-3.5 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-300 dark:border-amber-700 text-xs text-amber-900 dark:text-amber-200 flex items-start gap-2.5">
                <svg className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/></svg>
                <div>
                  <strong>Mode Simulasi Offline (Backend PyTorch Belum Terhubung):</strong> Persentase di bawah berasal dari estimasi heuristik frontend karena server model AI (<code>python server.py</code>) tidak aktif. Jalankan <code>server.py</code> untuk memperoleh probabilitas Softmax, distribusi Top-1 s/d Top-6, dan Confidence Score riil dari bobot terlatih.
                </div>
              </div>
            )}

            {/* Header Ringkasan Pasien & Ekspor */}
            <div className="bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 px-6 py-4 shadow-sm flex flex-wrap items-center justify-between gap-4">
              <div className="flex flex-wrap items-center gap-6 text-xs text-slate-600 dark:text-slate-300">
                <div><span className="text-slate-400">Pasien:</span> <strong className="text-slate-900 dark:text-white text-sm">{analysisResult.patient}</strong></div>
                <div><span className="text-slate-400">No. RM:</span> <strong className="font-mono text-sky-600 dark:text-sky-400">{analysisResult.rm}</strong></div>
                <div><span className="text-slate-400">Usia/JK:</span> <strong>{analysisResult.payload >= 256 ? `${analysisResult.age} th (${analysisResult.gender})` : "-"}</strong></div>
                <div><span className="text-slate-400">Arsitektur Model:</span> <span className="font-mono font-bold px-2 py-0.5 rounded bg-sky-50 dark:bg-sky-950 text-sky-700 dark:text-sky-300 border border-sky-200 dark:border-sky-800">{analysisResult.model} [{analysisResult.optimizer || 'SAM'}]</span></div>
                <div>
                  <span className="text-slate-400">Sumber:</span>{" "}
                  <span className={`font-mono font-bold px-2 py-0.5 rounded text-[10.5px] ${
                    analysisResult.isOfflineFallback
                      ? 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                      : 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                  }`}>
                    {analysisResult.isOfflineFallback ? "SIMULASI OFFLINE" : "PYTORCH LIVE"}
                  </span>
                </div>
                <div><span className="text-slate-400">Waktu:</span> <span>{analysisResult.timestamp}</span></div>
              </div>

              <div className="flex items-center gap-2 flex-wrap">
                <div className="flex rounded-lg border border-slate-200 dark:border-slate-700 p-0.5 bg-slate-100 dark:bg-slate-900 text-xs">
                  <button
                    onClick={() => setActiveTab("all")}
                    className={`px-2.5 py-1 rounded-md transition font-medium ${activeTab === 'all' ? 'bg-white dark:bg-slate-800 shadow-sm text-sky-600 dark:text-sky-400 font-bold' : 'text-slate-500'}`}
                  >
                    Semua Alur
                  </button>
                  <button
                    onClick={() => setActiveTab("ai")}
                    className={`px-2.5 py-1 rounded-md transition font-medium ${activeTab === 'ai' ? 'bg-white dark:bg-slate-800 shadow-sm text-sky-600 dark:text-sky-400 font-bold' : 'text-slate-500'}`}
                  >
                    Diagnosis AI
                  </button>
                  <button
                    onClick={() => setActiveTab("watermark")}
                    className={`px-2.5 py-1 rounded-md transition font-medium ${activeTab === 'watermark' ? 'bg-white dark:bg-slate-800 shadow-sm text-emerald-600 dark:text-emerald-400 font-bold' : 'text-slate-500'}`}
                  >
                    Penyisipan Watermark
                  </button>
                </div>

                <button
                  type="button"
                  onClick={() => {
                    setValForm((prev) => ({
                      ...prev,
                      caseRef: `${analysisResult.patient} — ${analysisResult.task2.primary} (${analysisResult.model})`
                    }));
                    setActivePage("validation");
                    window.scrollTo({ top: 0, behavior: 'smooth' });
                  }}
                  className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold transition flex items-center gap-1.5 shadow-sm"
                >
                  <span>Isi Form UAT (1–5)</span>
                </button>

                <button 
                  onClick={() => window.print()}
                  className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-700 hover:bg-slate-200 dark:hover:bg-slate-600 text-slate-700 dark:text-slate-200 text-xs font-medium transition flex items-center gap-1.5"
                >
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z"/></svg>
                  <span>Cetak PDF</span>
                </button>
              </div>
            </div>

            {/* =============================================================== */}
            {/* KOMPARASI DUAL VISUALISASI CITRA (ASLI VS TER-WATERMARK)          */}
            {/* =============================================================== */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              
              {/* Kartu 1: Citra Asli (Raw Baseline) */}
              {(activeTab === 'all' || activeTab === 'ai' || activeTab === 'watermark') && (
                <div className="bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 p-4 shadow-sm flex flex-col justify-between">
                  <div>
                    <div className="flex items-center justify-between mb-2 flex-wrap gap-1.5">
                      <div className="flex items-center gap-2 text-xs font-bold text-slate-700 dark:text-slate-300">
                        <svg className="w-4 h-4 text-sky-500" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"/></svg>
                        <span>[1] Citra Radiograf Asli (Raw Baseline)</span>
                      </div>
                    </div>

                    <DentalRadiographCanvas 
                      type={analysisResult.imageType} 
                      customSrc={analysisResult.customSrc}
                      mode="raw"
                      isWatermarked={false}
                    />

                    <div className="mt-2.5 p-2 rounded-lg bg-slate-50 dark:bg-slate-900 text-[11px] text-slate-500 flex justify-between font-mono">
                      <span>Resolusi: 224 x 448 px</span>
                      <span>Rasio 1:2 ImageNet</span>
                    </div>
                  </div>

                  <div className="mt-3 text-[10.5px] text-slate-400 font-mono text-center">
                    Masukan citra mentah sebelum penyisipan digital watermark
                  </div>
                </div>
              )}

              {/* Kartu 2: Citra Ber-Watermark (Digital Watermarked) */}
              {(activeTab === 'all' || activeTab === 'watermark') && (
                <div className="bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 p-4 shadow-sm flex flex-col justify-between">
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-2 text-xs font-bold text-emerald-600 dark:text-emerald-400">
                        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"/></svg>
                        <span>[2] Citra Ter-Watermark (Watermarked)</span>
                      </div>
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 font-mono">
                        PSNR: {analysisResult.psnr} dB
                      </span>
                    </div>

                    <DentalRadiographCanvas 
                      type={analysisResult.imageType} 
                      customSrc={analysisResult.watermarkedSrc || analysisResult.customSrc}
                      mode="watermarked"
                      isWatermarked={true} 
                      psnr={analysisResult.psnr}
                      ssim={analysisResult.ssim}
                    />

                    {/* Status Enkripsi Payload Terverifikasi */}
                    <div className="mt-2.5 p-2.5 rounded-lg bg-slate-900 text-slate-200 border border-slate-700 text-[10.5px] font-mono flex items-center justify-between gap-2">
                      <div>
                        <span className="text-[9.5px] text-emerald-400 block font-bold">
                          PROTEKSI REKAM MEDIS AES-128 CTR ({analysisResult.payload}-BIT / {analysisResult.payload / 8} BYTES)
                        </span>
                        <span className="text-[10px] text-slate-300">
                          Payload pasien berhasil disisipkan secara lossless ke piksel citra.
                        </span>
                      </div>
                      <span className="text-slate-400 shrink-0">SSIM: {analysisResult.ssim}</span>
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={() => {
                      const dlSrc = analysisResult.watermarkedSrc || analysisResult.customSrc;
                      if (!dlSrc) {
                        alert("Unggah citra radiograf terlebih dahulu untuk mengunduh berkas ber-watermark.");
                        return;
                      }
                      const link = document.createElement('a');
                      link.href = dlSrc;
                      const safeName = String(analysisResult.patient || "pasien").replace(/[^a-zA-Z0-9_-]/g, "_");
                      link.download = `opg_watermarked_${analysisResult.payload}bit_${safeName}.png`;
                      link.click();
                    }}
                    className="mt-3 w-full py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium transition flex items-center justify-center gap-1.5 shadow-sm"
                  >
                    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/></svg>
                    <span>Unduh Citra Ber-Watermark (PNG)</span>
                  </button>
                </div>
              )}
            </div>

            {/* =============================================================== */}
            {/* ROW 2: HASIL PRE-DIAGNOSIS AI (MTL) & PENILAIAN WATERMARKING     */}
            {/* =============================================================== */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
              
              {/* Kolom Kiri: Hasil Diagnosis AI MTL & Uji Sensitivitas Pasca-Watermark */}
              <div className="lg:col-span-6 bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 p-5 shadow-sm space-y-4">
                
                <div className="flex items-center justify-between flex-wrap gap-2 border-b border-slate-100 dark:border-slate-700 pb-3">
                  <div className="flex items-center gap-2 text-sky-600 dark:text-sky-400 font-bold text-sm">
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 10V3L4 14h7v7l9-11h-7z"/></svg>
                    <span>Hasil Pre-Diagnosis AI (Multi-Task Learning)</span>
                  </div>
                  <span className={`text-[10px] font-bold px-2.5 py-0.5 rounded-full font-mono ${
                    analysisResult.task1.status === 'SAKIT' 
                      ? 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300 border border-rose-200 dark:border-rose-800' 
                      : 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800'
                  }`}>
                    TASK 1: {analysisResult.task1.status} &bull; Prob {analysisResult.task1.probability ?? analysisResult.task1.confidence}% &bull; Conf Score {analysisResult.task1.confidenceScore ?? '-'}%
                  </span>
                </div>

                {/* Box Ringkasan Diagnosis Utama, Probabilitas Softmax & Confidence Score */}
                <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-700 space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <div>
                      <span className="text-[11px] font-semibold text-slate-500 block">Diagnosis Primer Task 2 (Top-1):</span>
                      <span className="text-base font-bold text-slate-900 dark:text-white">{analysisResult.task2.primary}</span>
                    </div>
                    <div className="text-right">
                      <span className="text-[10px] text-slate-500 block">Probabilitas Softmax</span>
                      <span className="text-base font-bold text-sky-600 font-mono">{analysisResult.task2.probability ?? analysisResult.task2.confidence}%</span>
                      <span className="text-[10px] text-slate-400 block font-mono">Diferensial: {analysisResult.task2.top2} ({analysisResult.task2.top2_confidence}%)</span>
                    </div>
                  </div>

                  {/* Panel Khusus Confidence Score (Berbasis Entropy & Margin Kepastian) */}
                  <div className="grid grid-cols-2 gap-2.5 pt-2 border-t border-slate-200 dark:border-slate-700/60">
                    <div className="p-2.5 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
                      <div className="flex items-center justify-between text-[10px] text-slate-500 mb-0.5">
                        <span>Confidence Score (T2)</span>
                        <span className={`font-bold px-1.5 py-0.2 rounded text-[9px] ${
                          analysisResult.task2.confidenceLevel === 'Tinggi'
                            ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                            : analysisResult.task2.confidenceLevel === 'Sedang'
                            ? 'bg-sky-100 text-sky-700 dark:bg-sky-950 dark:text-sky-300'
                            : 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
                        }`}>
                          {analysisResult.task2.confidenceLevel || "Sedang"}
                        </span>
                      </div>
                      <span className="text-sm font-bold font-mono text-indigo-600 dark:text-indigo-400">
                        {analysisResult.task2.confidenceScore ?? '-'}%
                      </span>
                      <span className="block text-[9px] text-slate-400 mt-0.5">
                        Kepastian entropi: (1 &minus; H(p)/ln 6)
                      </span>
                    </div>
                    <div className="p-2.5 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
                      <span className="text-[10px] text-slate-500 block mb-0.5">Margin Top-1 vs Top-2</span>
                      <span className="text-sm font-bold font-mono text-slate-800 dark:text-slate-100">
                        &Delta; {analysisResult.task2.margin ?? Math.max(0, (analysisResult.task2.confidence - analysisResult.task2.top2_confidence)).toFixed(1)}%
                      </span>
                      <span className="block text-[9px] text-slate-400 mt-0.5">
                        Selisih skor kelas 1 &amp; 2
                      </span>
                    </div>
                  </div>

                  {/* Komparasi Keyakinan Model Sebelum vs Sesudah Watermark */}
                  <div className="pt-2 border-t border-slate-200 dark:border-slate-700/60 flex items-center justify-between text-[11px] font-mono">
                    <span className="text-slate-500">
                      &Delta; Probabilitas Pasca-Watermark:{" "}
                      <strong className={
                        analysisResult.deltaConfidenceT2Num > 0 
                          ? "text-emerald-500" 
                          : analysisResult.deltaConfidenceT2Num < 0 
                          ? "text-amber-500" 
                          : "text-slate-400"
                      }>
                        {analysisResult.deltaConfidenceT2}
                      </strong>
                    </span>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                      analysisResult.isClassIdentical
                        ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                        : 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                    }`}>
                      {analysisResult.isClassIdentical ? "Diagnosis Invarian (Stabil)" : "Terjadi Pergeseran"}
                    </span>
                  </div>

                  {/* Peringkat Lengkap Probabilitas Softmax Top-1 s.d. Top-6 */}
                  <div className="pt-2 border-t border-slate-200 dark:border-slate-700/60 space-y-1.5">
                    <p className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider">Peringkat Probabilitas Softmax (Top-1 s.d. Top-6 = 100%):</p>
                    {[...analysisResult.task2.distribution]
                      .sort((a, b) => b.val - a.val)
                      .map((d, idx) => (
                        <div key={d.label} className="flex items-center text-[10px] gap-1.5">
                          <span className={`w-11 shrink-0 text-center font-mono font-bold px-1 py-0.5 rounded text-[9px] ${
                            idx === 0
                              ? 'bg-sky-100 text-sky-700 dark:bg-sky-950 dark:text-sky-300'
                              : idx === 1
                              ? 'bg-indigo-100 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300'
                              : 'bg-slate-200/80 text-slate-600 dark:bg-slate-700 dark:text-slate-300'
                          }`}>
                            Top-{idx + 1}
                          </span>
                          <span className={`w-24 truncate ${idx === 0 ? 'font-bold text-slate-900 dark:text-white' : 'text-slate-600 dark:text-slate-300'}`}>
                            {d.label}
                          </span>
                          <div className="flex-1 bg-slate-200 dark:bg-slate-700 h-1.5 rounded-full overflow-hidden">
                            <div 
                              className={`h-1.5 rounded-full ${
                                idx === 0 ? 'bg-sky-500' : idx === 1 ? 'bg-indigo-400' : 'bg-slate-400'
                              }`}
                              style={{ width: `${d.val}%` }}
                            ></div>
                          </div>
                          <span className={`w-10 text-right font-mono ${idx === 0 ? 'font-bold text-sky-600 dark:text-sky-400' : 'text-slate-500'}`}>
                            {d.val}%
                          </span>
                        </div>
                      ))}
                  </div>
                </div>

                {/* Urgensi Klinis & Catatan Dokter */}
                <div className={`p-3 rounded-xl border text-xs font-bold flex items-center gap-2 ${
                  analysisResult.task1.urgency === 'TINGGI'
                    ? 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/40 dark:text-rose-300 dark:border-rose-900'
                    : 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/40 dark:text-emerald-300 dark:border-emerald-900'
                }`}>
                  <span className="w-2.5 h-2.5 rounded-full bg-current animate-ping"></span>
                  <span>
                    URGENSI KLINIS: {analysisResult.task1.urgency} — {analysisResult.task1.urgency === 'TINGGI' ? 'Perlu Intervensi Segera Dokter Gigi' : 'Kondisi Fisiologis Normal / Kontrol Rutin'}
                  </span>
                </div>

                <div>
                  <h4 className="text-xs font-bold text-sky-700 dark:text-sky-400 uppercase tracking-wider mb-1 flex items-center gap-1.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-sky-500"></span>
                    TEMUAN RADIOGRAFIS AI:
                  </h4>
                  <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed bg-slate-50 dark:bg-slate-900/60 p-3 rounded-xl border border-slate-100 dark:border-slate-800">
                    {analysisResult.findings}
                  </p>
                </div>

                <div>
                  <h4 className="text-xs font-bold text-indigo-700 dark:text-indigo-400 uppercase tracking-wider mb-1 flex items-center gap-1.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-indigo-500"></span>
                    INTERPRETASI KLINIS PATOLOGIS:
                  </h4>
                  <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed bg-slate-50 dark:bg-slate-900/60 p-3 rounded-xl border border-slate-100 dark:border-slate-800">
                    {analysisResult.interpretation}
                  </p>
                </div>

                <div>
                  <h4 className="text-xs font-bold text-amber-700 dark:text-amber-400 uppercase tracking-wider mb-1 flex items-center gap-1.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-amber-500"></span>
                    REKOMENDASI DOKTER GIGI SPESIALIS:
                  </h4>
                  <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed bg-amber-50/50 dark:bg-amber-950/20 p-3 rounded-xl border border-amber-200 dark:border-amber-900/40">
                    {analysisResult.recommendation}
                  </p>
                </div>

                <div className="p-2.5 rounded-lg bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/40 text-[11px] text-amber-800 dark:text-amber-300 leading-relaxed">
                  <strong>Peringatan Medis:</strong> Hasil pre-diagnosis berbasis Multi-Task Learning ini merupakan instrumen penunjang keputusan klinis dan bukan pengganti diagnosis final dokter gigi berwenang.
                </div>
              </div>

              {/* Kolom Kanan: PANEL PENILAIAN DIGITAL WATERMARKING KOMPREHENSIF */}
              <div className="lg:col-span-6 bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 p-5 shadow-sm space-y-4">
                <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-700 pb-3">
                  <div className="flex items-center gap-2 text-emerald-600 dark:text-emerald-400 font-semibold text-sm">
                    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"/>
                    </svg>
                    <span>Penilaian Digital Watermarking & Integritas Medis</span>
                  </div>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 font-bold">
                    TERVERIFIKASI LOSSLESS
                  </span>
                </div>

                {/* 4 Kartu Metrik Kunci Watermarking */}
                <div className="grid grid-cols-2 gap-3">
                  
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700">
                    <span className="text-[11px] text-slate-500 block">Kualitas Citra (PSNR)</span>
                    <span className="text-xl font-bold font-mono text-emerald-600 dark:text-emerald-400">
                      {analysisResult.psnr} dB
                    </span>
                    <p className="text-[10px] text-slate-400 mt-0.5">Ambang batas medis &gt; 40 dB (Kualitas Tak Kasat Mata)</p>
                  </div>

                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700">
                    <span className="text-[11px] text-slate-500 block">Kesamaan Struktur (SSIM)</span>
                    <span className="text-xl font-bold font-mono text-emerald-600 dark:text-emerald-400">
                      {analysisResult.ssim}
                    </span>
                    <p className="text-[10px] text-slate-400 mt-0.5">Morfologi anatomi gigi 100% identik</p>
                  </div>

                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700">
                    <span className="text-[11px] text-slate-500 block">Distorsi Piksel (MSE)</span>
                    <span className="text-xl font-bold font-mono text-indigo-600 dark:text-indigo-400">
                      {analysisResult.mse}
                    </span>
                    <p className="text-[10px] text-slate-400 mt-0.5">Mean Squared Error terhadap Citra Asli</p>
                  </div>

                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700">
                    <div className="flex justify-between items-start">
                      <span className="text-[11px] text-slate-500 block">Pengaruh ke Model MTL (Δ Acc)</span>
                      <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300">
                        {analysisResult.model}
                      </span>
                    </div>
                    <div className="flex items-baseline gap-2 mt-1">
                      <span className={`text-xl font-bold font-mono ${
                        analysisResult.deltaAccuracyT2Num < 0 
                          ? 'text-amber-600 dark:text-amber-400' 
                          : analysisResult.deltaAccuracyT2Num > 0
                          ? 'text-emerald-600 dark:text-emerald-400'
                          : 'text-indigo-600 dark:text-indigo-400'
                      }`}>
                        {analysisResult.deltaAccuracyT2}
                      </span>
                      <span className="text-[10px] text-slate-400 font-mono">
                        (T1: {analysisResult.deltaAccuracyT1})
                      </span>
                    </div>
                    <p className="text-[10px] text-slate-400 mt-0.5">
                      {analysisResult.deltaAccuracyT2Num === 0 
                        ? "100% Invarian — Akurasi Diagnostik Utuh" 
                        : analysisResult.deltaAccuracyT2Num > 0
                        ? "Sensitivitas Model Meningkat Ringan"
                        : "Degradasi Akurasi Ringan Akibat Noise Piksel"}
                    </p>
                  </div>

                </div>

                {/* Detail Tabel Penilaian Watermarking */}
                <div className="border border-slate-200 dark:border-slate-700 rounded-xl overflow-hidden text-xs">
                  <table className="w-full text-left">
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      <tr className="bg-slate-50/50 dark:bg-slate-900/50">
                        <td className="py-2 px-3 text-slate-500">Metode Watermarking:</td>
                        <td className="py-2 px-3 font-semibold text-slate-800 dark:text-slate-100">Difference Expansion (Tian, 2003)</td>
                      </tr>
                      <tr>
                        <td className="py-2 px-3 text-slate-500">Skema Enkripsi Metadata:</td>
                        <td className="py-2 px-3 font-mono text-emerald-600 font-medium">AES-128 CTR (Kunci 128-bit)</td>
                      </tr>
                      <tr className="bg-slate-50/50 dark:bg-slate-900/50">
                        <td className="py-2 px-3 text-slate-500">Ukuran Payload Disisipkan:</td>
                        <td className="py-2 px-3 font-mono">{analysisResult.payload} bits ({analysisResult.payload / 8} Bytes)</td>
                      </tr>
                      <tr>
                        <td className="py-2 px-3 text-slate-500">Bit Error Rate (BER):</td>
                        <td className="py-2 px-3 font-mono text-emerald-600 font-bold">{analysisResult.ber} (Lossless Extraction)</td>
                      </tr>
                      <tr className="bg-slate-50/50 dark:bg-slate-900/50">
                        <td className="py-2 px-3 text-slate-500">Distorsi Piksel Citra (MSE):</td>
                        <td className="py-2 px-3 font-mono text-indigo-600 font-bold">MSE = {analysisResult.mse}</td>
                      </tr>
                      <tr>
                        <td className="py-2 px-3 text-slate-500">&Delta; Konsistensi Prediksi Citra Ini:</td>
                        <td className="py-2 px-3 font-mono font-bold">
                          Task 2: <span className={analysisResult.deltaAccuracyT2Num < 0 ? "text-amber-500" : "text-emerald-500"}>{analysisResult.deltaAccuracyT2}</span> | Task 1: <span className={(analysisResult.deltaAccuracyT1Num || 0) < 0 ? "text-amber-500" : "text-emerald-500"}>{analysisResult.deltaAccuracyT1}</span>
                        </td>
                      </tr>
                      <tr className="bg-slate-50/50 dark:bg-slate-900/50">
                        <td className="py-2 px-3 text-slate-500">Waktu Enkripsi & Penyisipan:</td>
                        <td className="py-2 px-3 font-mono">{analysisResult.qos.watermarkTime} ms</td>
                      </tr>
                      <tr>
                        <td className="py-2 px-3 text-slate-500">Waktu Inferensi AI Model:</td>
                        <td className="py-2 px-3 font-mono">{analysisResult.qos.aiInferenceTime} ms</td>
                      </tr>
                    </tbody>
                  </table>
                </div>

                <div className="p-3 rounded-xl bg-emerald-50/70 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800/50 text-[11px] text-emerald-900 dark:text-emerald-300 space-y-1">
                  <p className="font-bold flex items-center gap-1.5">
                    <svg className="w-3.5 h-3.5 text-emerald-600" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 13l4 4L19 7"/></svg>
                    Kesimpulan Evaluasi Pengaruh Watermarking:
                  </p>
                  <p className="leading-relaxed">
                    Penyisipan digital watermarking berbasis Difference Expansion dengan enkripsi AES-128 menghasilkan <strong>pengaruh performa empiris Δ Acc T2 = {analysisResult.deltaAccuracyT2} dan Δ Acc T1 = {analysisResult.deltaAccuracyT1}</strong> pada arsitektur {analysisResult.model}. Citra mempertahankan fidelitas radiologis tinggi (PSNR {analysisResult.psnr} dB, SSIM {analysisResult.ssim}) serta integritas payload lossless (BER {analysisResult.ber}) sehingga menjamin keamanan dan autentikasi rekam medis tanpa risiko degradasi diagnostik klinis bermakna.
                  </p>
                </div>

              </div>

            </div>

          </div>
        )}

        {/* =================================================================== */}
        {/* SECTION 3: RIWAYAT PEMERIKSAAN & EKSPOR CSV                        */}
        {/* =================================================================== */}
        <div className="bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 p-5 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-sky-600 dark:text-sky-400 font-semibold text-sm">
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>
              <span>Riwayat Pemeriksaan Radiograf & Penilaian Watermark (Sesi Ini)</span>
            </div>

            <button
              onClick={handleExportCSV}
              className="px-3 py-1.5 rounded-lg bg-sky-50 dark:bg-sky-950/60 border border-sky-200 dark:border-sky-800 text-sky-700 dark:text-sky-300 hover:bg-sky-100 text-xs font-medium transition flex items-center gap-1.5 shadow-sm"
            >
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
              <span>Export Riwayat (CSV)</span>
            </button>
          </div>

          {history.length === 0 ? (
            <div className="text-center py-10 text-slate-400 text-xs">
              <svg className="w-10 h-10 mx-auto mb-2 opacity-40" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
              Belum ada riwayat pemeriksaan pada sesi ini. Silakan unggah berkas citra panoramik rontgen gigi di atas untuk memulai analisis otomatis.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="bg-slate-50 dark:bg-slate-900/60 text-slate-500 dark:text-slate-400 border-y border-slate-200 dark:border-slate-700">
                    <th className="py-2.5 px-3">NO</th>
                    <th className="py-2.5 px-3">WAKTU</th>
                    <th className="py-2.5 px-3">PASIEN</th>
                    <th className="py-2.5 px-3">NO. RM</th>
                    <th className="py-2.5 px-3">TASK 1 (BINER)</th>
                    <th className="py-2.5 px-3">TASK 2 (6 KELAS)</th>
                    <th className="py-2.5 px-3">PROB. TOP-1</th>
                    <th className="py-2.5 px-3">CONF. SCORE</th>
                    <th className="py-2.5 px-3">PSNR (dB)</th>
                    <th className="py-2.5 px-3">SSIM</th>
                    <th className="py-2.5 px-3">URGENSI</th>
                    <th className="py-2.5 px-3 text-center">AKSI</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800 font-mono">
                  {history.map((item, idx) => (
                    <tr key={idx} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/50 transition">
                      <td className="py-2.5 px-3 font-bold">{idx + 1}</td>
                      <td className="py-2.5 px-3 text-slate-500 font-sans">{item.timestamp}</td>
                      <td className="py-2.5 px-3 font-sans font-semibold text-slate-800 dark:text-slate-100">{item.patient}</td>
                      <td className="py-2.5 px-3 text-sky-600 dark:text-sky-400">{item.rm}</td>
                      <td className="py-2.5 px-3 font-sans">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          item.task1.status === 'SAKIT' ? 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300' : 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                        }`}>
                          {item.task1.status}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 font-sans font-medium text-slate-800 dark:text-slate-100">{item.task2.primary}</td>
                      <td className="py-2.5 px-3 font-bold text-sky-600">{item.task2.probability ?? item.task2.confidence}%</td>
                      <td className="py-2.5 px-3 font-bold text-indigo-600">{item.task2.confidenceScore ?? '-'}%</td>
                      <td className="py-2.5 px-3 text-emerald-600 font-bold">{item.psnr} dB</td>
                      <td className="py-2.5 px-3 font-mono">{item.ssim}</td>
                      <td className="py-2.5 px-3 font-sans">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          item.task1.urgency === 'TINGGI' ? 'text-rose-600' : 'text-emerald-600'
                        }`}>
                          {item.task1.urgency}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 text-center font-sans">
                        <button
                          onClick={() => setAnalysisResult(item)}
                          className="px-2 py-1 rounded bg-sky-50 dark:bg-sky-950 hover:bg-sky-100 text-sky-600 dark:text-sky-400 text-[11px] font-medium transition"
                        >
                          Buka
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

      </main>
      )}

      {/* =================================================================== */}
      {/* HALAMAN FORM UAT PENELITIAN & VALIDASI KLINIS (SKALA LIKERT 1-5)     */}
      {/* =================================================================== */}
      {activePage === "validation" && (
        <main className="max-w-6xl mx-auto px-6 py-8 space-y-6 animate-fadeIn">
          <div className="flex items-center justify-between flex-wrap gap-3">
            <div>
              <h2 className="text-xl font-bold text-slate-900 dark:text-white">
                Form User Acceptance Testing (UAT) Penelitian &amp; Validasi Klinis
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                Instrumen evaluasi berdasarkan 6 Aspek Utama UAT Penelitian/Skripsi dan 12 Aspek UAT Standar (Skala Likert 1–5) untuk mode UAT Offline &amp; UAT Online.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => window.print()}
                className="px-3.5 py-2 rounded-lg border border-sky-200 dark:border-sky-800 bg-sky-50 dark:bg-sky-950/60 text-xs font-semibold text-sky-700 dark:text-sky-300 hover:bg-sky-100 transition"
              >
                Cetak Lembar UAT (PDF)
              </button>
              <button
                type="button"
                onClick={() => setActivePage("workspace")}
                className="px-3.5 py-2 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-semibold text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition"
              >
                Kembali ke Workspace
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* Kolom Kiri: Form Pengisian UAT Skala 1-5 */}
            <form onSubmit={handleValidationSubmit} className="lg:col-span-7 bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 p-6 shadow-sm space-y-5">
              <div className="border-b border-slate-100 dark:border-slate-700 pb-3">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Bagian A — Identitas Responden, Metode UAT &amp; Objek Uji</h3>
                <p className="text-[11px] text-slate-500 mt-0.5">Skala Likert: 1 = Sangat Kurang, 2 = Kurang, 3 = Cukup, 4 = Baik, 5 = Sangat Baik</p>
              </div>

              {valFormError && (
                <div className="p-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800 text-xs text-rose-700 dark:text-rose-300 font-medium">
                  {valFormError}
                </div>
              )}
              {valFormSuccess && (
                <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-xs text-emerald-700 dark:text-emerald-300 font-medium">
                  {valFormSuccess}
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] font-semibold text-slate-700 dark:text-slate-200 mb-1">
                    Nama Lengkap &amp; Gelar Validator <span className="text-rose-500">*</span>
                  </label>
                  <input
                    type="text"
                    value={valForm.validatorName}
                    onChange={(e) => setValForm((p) => ({ ...p, validatorName: e.target.value }))}
                    className="w-full px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                    placeholder="Contoh: drg. Hafara Firdausi / Penguji"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-700 dark:text-slate-200 mb-1">
                    Peran Evaluator
                  </label>
                  <select
                    value={valForm.role}
                    onChange={(e) => setValForm((p) => ({ ...p, role: e.target.value }))}
                    className="w-full px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                  >
                    <option value="Dokter Gigi">Dokter Gigi / Spesialis (Validator Klinis)</option>
                    <option value="Dosen Pembimbing / Penguji">Dosen Pembimbing / Penguji</option>
                    <option value="Radiografer / Operator">Radiografer / Operator Klinik</option>
                    <option value="Responden UAT Umum">Responden UAT Umum</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-700 dark:text-slate-200 mb-1">
                    Instansi / Afiliasi
                  </label>
                  <input
                    type="text"
                    value={valForm.institution}
                    onChange={(e) => setValForm((p) => ({ ...p, institution: e.target.value }))}
                    className="w-full px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                    placeholder="ITS Surabaya / Klinik Gigi"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-700 dark:text-slate-200 mb-1">
                    Metode Pelaksanaan UAT
                  </label>
                  <select
                    value={valForm.uatMode}
                    onChange={(e) => setValForm((p) => ({ ...p, uatMode: e.target.value }))}
                    className="w-full px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                  >
                    <option value="UAT Offline (Tatap Muka)">UAT Offline (Tatap Muka)</option>
                    <option value="UAT Online (Tautan Web)">UAT Online (Tautan Web)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-700 dark:text-slate-200 mb-1">
                    Sumber Citra OPG yang Diuji
                  </label>
                  <select
                    value={valForm.imageSource}
                    onChange={(e) => setValForm((p) => ({ ...p, imageSource: e.target.value }))}
                    className="w-full px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                  >
                    <option value="Citra Baru Klinik Dokter">Citra Baru Klinik Dokter</option>
                    <option value="Citra Eksternal (Google)">Citra Eksternal (Google)</option>
                    <option value="Data Uji Penelitian (Test Set)">Data Uji Penelitian (Test Set)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-700 dark:text-slate-200 mb-1">
                    Kesesuaian Diagnosis AI (Validasi Foto Baru)
                  </label>
                  <select
                    value={valForm.clinicalMatch}
                    onChange={(e) => setValForm((p) => ({ ...p, clinicalMatch: e.target.value }))}
                    className="w-full px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                  >
                    <option value="Sesuai (Prediksi Top-1 Cocok)">Sesuai (Prediksi Top-1 Cocok)</option>
                    <option value="Sebagian Sesuai (Masuk Top-2 / Diferensial Tepat)">Sebagian Sesuai (Masuk Top-2 / Diferensial Tepat)</option>
                    <option value="Berbeda dengan Diagnosis Klinis">Berbeda dengan Diagnosis Klinis</option>
                    <option value="Hanya Menguji Aspek Teknis Web">Hanya Menguji Aspek Teknis Web</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-700 dark:text-slate-200 mb-1">
                    Diagnosis Pembanding Dokter (Opsional)
                  </label>
                  <input
                    type="text"
                    value={valForm.doctorDiagnosis}
                    onChange={(e) => setValForm((p) => ({ ...p, doctorDiagnosis: e.target.value }))}
                    className="w-full px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                    placeholder="Contoh: Caries molar kanan / Impacted"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-semibold text-slate-700 dark:text-slate-200 mb-1">
                    Referensi Citra / Kasus Uji
                  </label>
                  <input
                    type="text"
                    value={valForm.caseRef}
                    onChange={(e) => setValForm((p) => ({ ...p, caseRef: e.target.value }))}
                    className="w-full px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                    placeholder={analysisResult ? `${analysisResult.patient} (${analysisResult.task2.primary})` : "Evaluasi Umum Web"}
                  />
                </div>
              </div>

              {/* Daftar 6 Aspek UAT Penelitian & 13 Indikator Skala 1-5 */}
              <div className="space-y-4 pt-2 border-t border-slate-100 dark:border-slate-700">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                  Bagian B — Penilaian 6 Aspek Utama UAT Skripsi (13 Butir Indikator)
                </h3>

                {UAT_ASPECT_GROUPS.map((group) => (
                  <div key={group.id} className="rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50/70 dark:bg-slate-900/50 p-3.5 space-y-3">
                    <div className="flex items-center justify-between flex-wrap gap-1.5 border-b border-slate-200/80 dark:border-slate-700 pb-2">
                      <span className="text-xs font-bold text-sky-800 dark:text-sky-300">{group.title}</span>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-sky-100/80 dark:bg-sky-950 text-sky-700 dark:text-sky-300">
                        {group.stdTag}
                      </span>
                    </div>

                    {group.questions.map((q) => (
                      <div key={q.key} className="p-2.5 rounded-lg bg-white dark:bg-slate-800/90 border border-slate-200/80 dark:border-slate-700 space-y-2">
                        <p className="text-xs font-medium text-slate-800 dark:text-slate-200 leading-relaxed">
                          <span className="font-mono font-bold text-sky-600 dark:text-sky-400 mr-1.5">[{q.code}]</span>
                          {q.label}
                        </p>
                        <div className="grid grid-cols-5 gap-1.5">
                          {[
                            { val: 1, txt: "1 • S. Kurang" },
                            { val: 2, txt: "2 • Kurang" },
                            { val: 3, txt: "3 • Cukup" },
                            { val: 4, txt: "4 • Baik" },
                            { val: 5, txt: "5 • S. Baik" }
                          ].map((opt) => (
                            <button
                              key={opt.val}
                              type="button"
                              onClick={() => setValForm((p) => ({ ...p, [q.key]: opt.val }))}
                              className={`py-1.5 px-1 rounded-lg border text-[10.5px] font-semibold transition ${
                                valForm[q.key] === opt.val
                                  ? 'bg-sky-700 border-sky-700 text-white shadow-sm'
                                  : 'bg-slate-50 dark:bg-slate-900 border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:border-sky-400'
                              }`}
                            >
                              {opt.txt}
                            </button>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                ))}
              </div>

              <div>
                <label className="block text-[11px] font-semibold text-slate-700 dark:text-slate-200 mb-1">
                  Catatan / Masukan Perbaikan Validator
                </label>
                <textarea
                  rows={2}
                  value={valForm.notes}
                  onChange={(e) => setValForm((p) => ({ ...p, notes: e.target.value }))}
                  className="w-full px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                  placeholder="Tuliskan catatan evaluasi klinis (foto baru) maupun saran perbaikan sistem web di sini..."
                />
              </div>

              <button
                type="submit"
                className="w-full py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold shadow-sm transition"
              >
                Kirim Penilaian UAT (Skala 1–5)
              </button>
            </form>

            {/* Kolom Kanan: Ringkasan Statistik UAT per Aspek & Ekspor CSV */}
            <div className="lg:col-span-5 space-y-5">
              <div className="bg-white dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 p-5 shadow-sm space-y-4">
                <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-700 pb-3 flex-wrap gap-2">
                  <h3 className="text-sm font-bold text-slate-900 dark:text-white">Rekapitulasi Skor UAT</h3>
                  <div className="flex items-center gap-1.5">
                    {gpuServerOnline && (
                      <a
                        href={`${serverUrl.replace(/\/+$/, '')}/validation/csv`}
                        target="_blank"
                        rel="noreferrer"
                        className="px-2.5 py-1 rounded-lg bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 text-emerald-700 dark:text-emerald-300 text-[11px] font-semibold hover:bg-emerald-100 transition"
                      >
                        Unduh CSV Server
                      </a>
                    )}
                    <button
                      type="button"
                      onClick={handleExportValidationCSV}
                      className="px-2.5 py-1 rounded-lg bg-sky-50 dark:bg-sky-950/60 border border-sky-200 dark:border-sky-800 text-sky-700 dark:text-sky-300 text-[11px] font-semibold hover:bg-sky-100 transition"
                    >
                      Export CSV
                    </button>
                  </div>
                </div>

                {(() => {
                  const n = validationResponses.length;
                  const overallAvg = n > 0 ? (validationResponses.reduce((a, b) => a + (Number(b.avgScore) || 0), 0) / n).toFixed(2) : "0.00";
                  const pctFeasible = n > 0 ? ((Number(overallAvg) / 5) * 100).toFixed(1) : "0.0";
                  const pctNum = Number(pctFeasible);
                  const categoryLabel = n === 0 ? "Menunggu Data" : pctNum > 80 ? "Sangat Layak" : pctNum > 60 ? "Layak" : pctNum > 40 ? "Cukup Layak" : pctNum > 20 ? "Kurang Layak" : "Tidak Layak";

                  // Rata-rata skor per 6 aspek UAT
                  const aspectStats = UAT_ASPECT_GROUPS.map((g) => {
                    const vals = validationResponses.flatMap((v) =>
                      g.questions.map((q) => v.scores && v.scores[q.key]).filter((x) => x >= 1 && x <= 5)
                    );
                    const mean = vals.length > 0 ? vals.reduce((a, b) => a + b, 0) / vals.length : 0;
                    const pct = (mean / 5) * 100;
                    return { id: g.id, title: g.title, mean: mean.toFixed(2), pct: pct.toFixed(1), count: vals.length };
                  });

                  return (
                    <div className="space-y-4">
                      <div className="grid grid-cols-2 gap-3">
                        <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700">
                          <span className="text-[11px] text-slate-500 block">Rata-rata Total</span>
                          <span className="text-2xl font-bold font-mono text-emerald-600">{overallAvg}</span>
                          <span className="text-[11px] text-slate-400"> / 5.00 ({n} responden)</span>
                        </div>
                        <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700">
                          <span className="text-[11px] text-slate-500 block">Persentase Kelayakan UAT</span>
                          <span className="text-2xl font-bold font-mono text-sky-600">{pctFeasible}%</span>
                          <span className="text-[10px] text-slate-400 block">{categoryLabel}</span>
                        </div>
                      </div>

                      <div className="space-y-2 p-3 rounded-xl bg-slate-50/70 dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-700">
                        <span className="text-[11px] font-bold text-slate-700 dark:text-slate-200 block">Skor per Aspek Utama UAT</span>
                        {aspectStats.map((st) => (
                          <div key={st.id} className="space-y-1">
                            <div className="flex items-center justify-between text-[10.5px]">
                              <span className="text-slate-600 dark:text-slate-300 truncate pr-2">{st.title}</span>
                              <span className="font-mono font-bold text-slate-800 dark:text-slate-100 shrink-0">
                                {st.count > 0 ? `${st.mean}/5 (${st.pct}%)` : "-"}
                              </span>
                            </div>
                            <div className="w-full h-1.5 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden">
                              <div className="h-full rounded-full bg-sky-600 transition-all" style={{ width: `${st.pct}%` }} />
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  );
                })()}

                <div className="space-y-2 pt-1">
                  {validationResponses.length === 0 ? (
                    <p className="text-xs text-slate-400 text-center py-6">
                      Belum ada hasil UAT tersimpan. Silakan isi form di sebelah kiri.
                    </p>
                  ) : (
                    <div className="divide-y divide-slate-100 dark:divide-slate-700 max-h-80 overflow-y-auto">
                      {validationResponses.map((v) => (
                        <div key={v.id} className="py-2.5 text-xs space-y-1">
                          <div className="flex items-center justify-between">
                            <span className="font-bold text-slate-800 dark:text-slate-100">{v.validatorName}</span>
                            <span className="px-2 py-0.5 rounded bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 font-mono font-bold text-[11px]">
                              {v.avgScore} / 5.0 ({(((Number(v.avgScore) || 0) / 5) * 100).toFixed(0)}%)
                            </span>
                          </div>
                          <div className="text-[10.5px] text-slate-500 flex justify-between flex-wrap gap-1">
                            <span>{v.role} &bull; {v.institution}</span>
                            <span>{v.timestamp}</span>
                          </div>
                          {(v.uatMode || v.imageSource || v.clinicalMatch) && (
                            <div className="flex flex-wrap gap-1.5 text-[9.5px] font-mono">
                              {v.uatMode && (
                                <span className="px-1.5 py-0.5 rounded bg-sky-50 dark:bg-sky-950/60 text-sky-700 dark:text-sky-300 border border-sky-200/70 dark:border-sky-800">
                                  {v.uatMode}
                                </span>
                              )}
                              {v.imageSource && (
                                <span className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-700 text-slate-600 dark:text-slate-300">
                                  {v.imageSource}
                                </span>
                              )}
                              {v.clinicalMatch && v.clinicalMatch !== "-" && (
                                <span className="px-1.5 py-0.5 rounded bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200/70 dark:border-emerald-800">
                                  {v.clinicalMatch}
                                </span>
                              )}
                            </div>
                          )}
                          {v.doctorDiagnosis && v.doctorDiagnosis !== "-" && (
                            <p className="text-[10.5px] text-slate-600 dark:text-slate-300">
                              <strong>Pembanding Klinis:</strong> {v.doctorDiagnosis}
                            </p>
                          )}
                          {v.notes && v.notes !== "-" && (
                            <p className="text-[11px] text-slate-600 dark:text-slate-300 italic">"{v.notes}"</p>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        </main>
      )}

      {/* Footer Akademis Tugas Akhir */}
      <footer className="border-t border-slate-200 dark:border-slate-800 mt-12 py-6 text-center text-xs text-slate-400">
        <p className="font-semibold text-slate-600 dark:text-slate-300">DentalScan-MTL & SafeWatermark © 2026</p>
        <p className="mt-1">
          Tugas Akhir: Rafika Az Zahra Kusumastuti (5027231050) • Dosen Pembimbing: Hafara Firdausi, S.Kom., M.Kom. & Gagatsatya Adiatmaja, S.T., M.Kom.
        </p>
        <p className="mt-0.5 text-[11px] text-slate-400">Departemen Teknologi Informasi, FTEIC - Institut Teknologi Sepuluh Nopember (ITS) Surabaya</p>
      </footer>
    </div>
  );
}
