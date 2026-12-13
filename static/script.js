const area = document.getElementById("pesan-area");
const input = document.getElementById("input-pesan");
const form = document.getElementById("chat-form");
const bgPhoto = document.getElementById("bg-photo");

const chatSubtitle = document.getElementById("chat-subtitle");
const modeBadge = document.getElementById("mode-badge");
const progressStrip = document.getElementById("progress-strip");
const progressLabel = document.getElementById("progress-label");
const progressValue = document.getElementById("progress-value");
const progressFill = document.getElementById("progress-fill");

const spotlightImg = document.getElementById("spotlight-img");
const spotlightPill = document.getElementById("spotlight-pill");
const spotlightNav = document.getElementById("spotlight-nav");
const spotlightKicker = document.getElementById("spotlight-kicker");
const spotlightTitle = document.getElementById("spotlight-title");
const spotlightDesc = document.getElementById("spotlight-desc");
const spotlightTags = document.getElementById("spotlight-tags");
const spotlightMeter = document.getElementById("spotlight-meter");
const confidencePct = document.getElementById("confidence-pct");
const confidenceFill = document.getElementById("confidence-fill");
const confidenceOthers = document.getElementById("confidence-others");
const spotlightAskBtn = document.getElementById("spotlight-ask-btn");
const spotlightClassBtn = document.getElementById("spotlight-class-btn");
const spotPrevBtn = document.getElementById("spot-prev");
const spotNextBtn = document.getElementById("spot-next");

const kelasGrid = document.getElementById("kelas-grid");
const contextTitle = document.getElementById("context-title");
const contextSub = document.getElementById("context-sub");
const contextBadge = document.getElementById("context-badge");
const contextBody = document.getElementById("context-body");
const resetBtn = document.getElementById("tombol-reset");

const IKON = {
  "Mulai klasifikasi": "🔍",
  "Cari kelas hewan": "🔎",
  "Cari hewan lain": "🔎",
  "Materi kelas": "📖",
  "Kuis": "🎯",
  "Kuis lagi": "🎯",
  "Bantuan": "💡",
  "Daftar hewan": "📋",
  "Kenapa hasilnya begitu?": "💭",
  "Ulang": "🔄",
  "Menu": "🏠",
  "Mamalia": "🦁",
  "Burung": "🦜",
  "Reptil": "🐢",
  "Ikan": "🐟",
  "Amfibi": "🐸",
  "Serangga": "🐝",
  "Invertebrata": "🐙",
  "Lumba-lumba": "🐬",
  "Kucing": "🐱",
  "Katak": "🐸",
};

const state = {
  tahap: "menu",
  mode: "menu",
  katalog: null,
  spotlightIdx: 0,
  spotlightLock: false,
  activeClassId: null,
  spotlightAskText: "lumba-lumba",
  spotlightClassName: "Mamalia",
  sedangKirim: false,
};

function ikonDari(label) {
  if (IKON[label]) return IKON[label] + " ";
  if (label.indexOf("Materi ") === 0) return "📖 ";
  return "";
}

function setLatarBelakang(url) {
  const target = url || "/static/images/bg-wildlife.jpg";
  bgPhoto.style.backgroundImage = 'url("' + target + '")';
}

function hapusPilihan() {
  document.querySelectorAll(".pilihan").forEach(function (el) {
    el.remove();
  });
}

function tambahPesan(teks, pengirim) {
  const baris = document.createElement("div");
  baris.className = "baris " + pengirim;

  if (pengirim === "bot") {
    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = "🦉";
    baris.appendChild(avatar);
  }

  const gelembung = document.createElement("div");
  gelembung.className = "pesan " + pengirim;
  gelembung.textContent = teks;
  baris.appendChild(gelembung);

  area.appendChild(baris);
  area.scrollTop = area.scrollHeight;
}

function tampilkanTyping() {
  const baris = document.createElement("div");
  baris.className = "baris bot";
  baris.id = "typing-row";

  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = "🦉";
  baris.appendChild(avatar);

  const gelembung = document.createElement("div");
  gelembung.className = "pesan bot";
  gelembung.innerHTML = '<div class="typing-dots"><span></span><span></span><span></span></div>';
  baris.appendChild(gelembung);

  area.appendChild(baris);
  area.scrollTop = area.scrollHeight;
}

function sembunyikanTyping() {
  const row = document.getElementById("typing-row");
  if (row) row.remove();
}

function tambahPilihan(daftar) {
  if (!daftar || daftar.length === 0) return;
  const wadah = document.createElement("div");
  wadah.className = "pilihan";
  daftar.forEach(function (label) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = ikonDari(label) + label;
    b.addEventListener("click", function () {
      kirim(label);
    });
    wadah.appendChild(b);
  });
  area.appendChild(wadah);
  area.scrollTop = area.scrollHeight;
}

function perbaruiHeaderDanProgress(meta) {
  const mode = (meta && meta.mode) || "menu";
  const prog = meta && meta.progress;

  if (mode === "tanya" && prog) {
    modeBadge.textContent = "Klasifikasi";
    chatSubtitle.textContent = "Pertanyaan " + prog.current + " dari " + prog.total + " ciri";
    progressStrip.classList.remove("hidden");
    progressLabel.textContent = "Progres identifikasi ciri hewan";
    progressValue.textContent = prog.current + " / " + prog.total;
    progressFill.style.width = Math.round(((prog.current - 1) / prog.total) * 100) + "%";
  } else if (mode === "kuis" && prog) {
    modeBadge.textContent = "Kuis Live";
    chatSubtitle.textContent = "Skor saat ini: " + prog.skor + " benar";
    progressStrip.classList.remove("hidden");
    progressLabel.textContent = "Tantangan tebak kelas hewan";
    progressValue.textContent = "Soal " + prog.current + " / " + prog.total;
    progressFill.style.width = Math.round(((prog.current - 1) / prog.total) * 100) + "%";
  } else if (mode === "prediksi") {
    modeBadge.textContent = "Hasil Model";
    chatSubtitle.textContent = "Prediksi Random Forest selesai";
    progressStrip.classList.add("hidden");
  } else if (mode === "kuis_selesai" && prog) {
    modeBadge.textContent = "Kuis Selesai";
    chatSubtitle.textContent = "Skor akhir: " + prog.skor + " dari " + prog.total;
    progressStrip.classList.add("hidden");
  } else if (mode === "cari_hasil" || mode === "materi_hasil") {
    modeBadge.textContent = mode === "cari_hasil" ? "Info Hewan" : "Materi Kelas";
    chatSubtitle.textContent = "Ensiklopedia ZooBot · 100 Hewan";
    progressStrip.classList.add("hidden");
  } else {
    modeBadge.textContent = "Menu Utama";
    chatSubtitle.textContent = "Asisten Random Forest · Siap membantu";
    progressStrip.classList.add("hidden");
  }
}

function renderSpotlightData(data, dariCarousel) {
  if (!data) return;
  const kid = data.kelas_id || 1;
  spotlightImg.src = data.gambar || "/static/images/class-" + kid + ".jpg";
  spotlightImg.alt = data.judul || "Foto hewan";

  spotlightPill.className = "split-pill class-theme-" + kid;
  spotlightPill.innerHTML =
    '<span class="split-pill-left">Kelas ' + kid + "</span>" +
    '<span class="split-pill-right">' + (data.kelas_nama || "") + "</span>";

  spotlightKicker.textContent = data.subjudul || "Sorotan Satwa";
  spotlightTitle.textContent = data.judul || "ZooBot";
  spotlightDesc.textContent = data.catatan || "";

  if (dariCarousel) {
    spotlightNav.classList.remove("hidden");
  } else {
    spotlightNav.classList.add("hidden");
  }

  if (typeof data.peluang === "number") {
    spotlightMeter.classList.remove("hidden");
    confidencePct.textContent = data.peluang + "%";
    confidenceFill.style.width = data.peluang + "%";
    if (data.lainnya && data.lainnya.length > 0) {
      confidenceOthers.textContent =
        "Kemungkinan lain: " +
        data.lainnya.map(function (x) { return x.nama + " (" + x.persen + "%)"; }).join(", ");
    } else {
      confidenceOthers.textContent = "Model sangat yakin dengan kelas ini.";
    }
  } else {
    spotlightMeter.classList.add("hidden");
  }

  spotlightTags.innerHTML = "";
  (data.ciri || []).slice(0, 5).forEach(function (c) {
    const span = document.createElement("span");
    span.className = "tag-chip";
    span.textContent = c;
    spotlightTags.appendChild(span);
  });

  state.activeClassId = kid;
  state.spotlightClassName = data.kelas_nama || "Mamalia";
  if (data.tipe === "kelas" || data.tipe === "prediksi") {
    state.spotlightAskText = "Mulai klasifikasi";
    spotlightAskBtn.textContent = "🔍 Klasifikasi Baru";
  } else {
    state.spotlightAskText = data.ask || data.judul.split(" (")[0];
    spotlightAskBtn.textContent = "🔎 Cek di ZooBot";
  }
  spotlightClassBtn.textContent = "📖 Materi " + state.spotlightClassName;

  tandaiKelasAktif(kid);
  setLatarBelakang(data.bg_gambar || data.gambar);
}

function tampilkanSpotlightPopuler(index) {
  if (!state.katalog || !state.katalog.hewan_populer.length) return;
  const list = state.katalog.hewan_populer;
  state.spotlightIdx = (index + list.length) % list.length;
  const h = list[state.spotlightIdx];
  renderSpotlightData({
    tipe: "hewan",
    judul: h.tampil,
    ask: h.nama,
    subjudul: "Fakta Menarik · Klik Cek",
    kelas_id: h.kelas_id,
    kelas_nama: h.kelas_nama,
    gambar: h.gambar,
    bg_gambar: "/static/images/bg-wildlife.jpg",
    catatan: h.catatan,
    ciri: h.ciri.slice(0, 4),
  }, true);
}

function renderKelasGrid(kelasList) {
  kelasGrid.innerHTML = "";
  kelasList.forEach(function (k) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "kelas-tile kelas-c-" + k.id;
    btn.dataset.kelasId = String(k.id);
    btn.innerHTML =
      '<img class="kelas-thumb" src="' + k.gambar + '" alt="' + k.pendek + '">' +
      '<div class="kelas-info">' +
        '<div class="kelas-name">' + k.pendek + "</div>" +
        '<div class="kelas-count">' + k.jumlah + " hewan</div>" +
      "</div>";
    btn.addEventListener("click", function () {
      kirimPindahKonteks(k.pendek);
    });
    kelasGrid.appendChild(btn);
  });
}

function tandaiKelasAktif(kid) {
  document.querySelectorAll(".kelas-tile").forEach(function (el) {
    el.classList.toggle("active", Number(el.dataset.kelasId) === Number(kid));
  });
}

function renderContextWidget(meta) {
  const mode = (meta && meta.mode) || "menu";

  if (mode === "tanya" || mode === "prediksi" || mode === "alasan") {
    const jawaban = (meta && meta.jawaban) || [];
    contextTitle.textContent = mode === "tanya" ? "Papan Ciri Terkumpul" : "Ringkasan Ciri Hewan";
    contextSub.textContent =
      mode === "tanya"
        ? "Rekap jawabanmu sejauh ini untuk model Random Forest"
        : "16 ciri yang kamu masukkan ke model";
    contextBadge.textContent = jawaban.length + " / 16 ciri";
    contextBody.innerHTML = "";

    if (jawaban.length === 0) {
      const p = document.createElement("p");
      p.className = "trait-empty";
      p.textContent = "Jawab pertanyaan pertama di chat untuk melihat ringkasan ciri di sini.";
      contextBody.appendChild(p);
      return;
    }

    const grid = document.createElement("div");
    grid.className = "trait-grid";
    jawaban.forEach(function (item) {
      const chip = document.createElement("span");
      chip.className = "trait-chip " + (item.positif ? "yes" : "no");
      chip.textContent = (item.fitur === "legs" ? "🐾 " : item.positif ? "✓ " : "✕ ") + item.label;
      grid.appendChild(chip);
    });
    contextBody.appendChild(grid);
    return;
  }

  if (mode === "kuis" || mode === "kuis_selesai") {
    const prog = (meta && meta.progress) || { current: 1, total: 5, skor: 0 };
    const selesai = Boolean(prog.selesai);
    contextTitle.textContent = "Papan Skor Kuis";
    contextSub.textContent = selesai ? "Putaran kuis selesai!" : "Tebak kelas dari 5 hewan acak";
    contextBadge.textContent = selesai ? "Selesai" : "Soal " + prog.current + "/" + prog.total;

    let dots = "";
    for (let i = 1; i <= prog.total; i++) {
      let cls = "quiz-dot";
      if (selesai || i < prog.current) cls += " done";
      else if (i === prog.current) cls += " current";
      dots += '<span class="' + cls + '">' + i + "</span>";
    }

    contextBody.innerHTML =
      '<div class="quiz-board">' +
        "<div>" +
          '<div class="quiz-score-big">' + prog.skor + " / " + prog.total + "</div>" +
          '<div class="quiz-score-label">' + (selesai ? "Skor Akhir Kamu" : "Jawaban Benar") + "</div>" +
        "</div>" +
        '<div class="quiz-stars">' + dots + "</div>" +
      "</div>";
    return;
  }

  contextTitle.textContent = "Hewan Pengecualian Seru";
  contextSub.textContent = "Sering bikin terkecoh — klik untuk tanya ZooBot";
  contextBadge.textContent = "Klik & Cek";
  contextBody.innerHTML = "";

  if (!state.katalog || !state.katalog.hewan_populer) return;
  const wrap = document.createElement("div");
  wrap.className = "popular-chips";
  state.katalog.hewan_populer.forEach(function (h) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "animal-chip";
    btn.innerHTML = '<img src="' + h.gambar + '" alt="' + h.nama + '"><span>' + h.nama + "</span>";
    btn.addEventListener("click", function () {
      kirimPindahKonteks(h.nama);
    });
    wrap.appendChild(btn);
  });
  contextBody.appendChild(wrap);
}

function terapkanMeta(meta) {
  if (!meta) return;
  state.tahap = meta.tahap || "menu";
  state.mode = meta.mode || "menu";

  perbaruiHeaderDanProgress(meta);
  renderContextWidget(meta);

  if (meta.spotlight) {
    state.spotlightLock = true;
    renderSpotlightData(meta.spotlight, false);
  } else if (state.mode === "menu") {
    state.spotlightLock = false;
    tampilkanSpotlightPopuler(state.spotlightIdx);
  }

  requestAnimationFrame(function () {
    area.scrollTop = area.scrollHeight;
  });
}

async function kirim(teksLangsung) {
  if (state.sedangKirim) return;
  const teks = (typeof teksLangsung === "string" ? teksLangsung : input.value).trim();
  if (!teks) return;

  state.sedangKirim = true;
  hapusPilihan();
  tambahPesan(teks, "user");
  input.value = "";
  tampilkanTyping();

  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pesan: teks }),
    });
    const data = await res.json();
    sembunyikanTyping();
    tambahPesan(data.balasan, "bot");
    tambahPilihan(data.pilihan);
    terapkanMeta(data.meta);
  } catch (e) {
    sembunyikanTyping();
    tambahPesan("Maaf, terjadi masalah koneksi ke server.", "bot");
  } finally {
    state.sedangKirim = false;
  }
}

async function kirimPindahKonteks(teks) {
  if (state.sedangKirim) return;
  if (state.tahap === "tanya" || state.tahap === "kuis") {
    try {
      await fetch("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pesan: "menu" }),
      });
    } catch (e) {
      // lanjut kirim pesan utama
    }
  }
  kirim(teks);
}

async function mulaiChat() {
  area.innerHTML = "";
  try {
    const res = await fetch("/awal");
    const data = await res.json();
    if (data.katalog) {
      state.katalog = data.katalog;
      renderKelasGrid(data.katalog.kelas);
      tampilkanSpotlightPopuler(0);
    }
    tambahPesan(data.balasan, "bot");
    tambahPilihan(data.pilihan);
    terapkanMeta(data.meta);
  } catch (e) {
    tambahPesan("Maaf, server belum bisa dihubungi.", "bot");
  }
}

form.addEventListener("submit", function (e) {
  e.preventDefault();
  kirim();
});

resetBtn.addEventListener("click", function () {
  mulaiChat();
});

document.querySelectorAll(".nav-pill[data-kirim]").forEach(function (btn) {
  btn.addEventListener("click", function () {
    kirimPindahKonteks(btn.dataset.kirim);
  });
});

spotPrevBtn.addEventListener("click", function () {
  tampilkanSpotlightPopuler(state.spotlightIdx - 1);
});

spotNextBtn.addEventListener("click", function () {
  tampilkanSpotlightPopuler(state.spotlightIdx + 1);
});

spotlightAskBtn.addEventListener("click", function () {
  kirimPindahKonteks(state.spotlightAskText);
});

spotlightClassBtn.addEventListener("click", function () {
  kirimPindahKonteks(state.spotlightClassName);
});

mulaiChat();
