(() => {
  const $ = (id) => document.getElementById(id);
  const avatar = $("avatar");
  const statePill = $("statePill");
  const stage = $("avatarStage");
  const chameleonImg = $("chameleonImg");
  const charBtn = $("characterToggle");
  const CHARACTERS = ["chameleon3d", "chameleon", "milo"];
  const CHAR_LABELS = { chameleon3d: "🦎 Tắc kè 3D", chameleon: "🦎 Tắc kè 2D", milo: "👦 Bạn MILO" };
  function setCharacter(name) {
    if (!CHARACTERS.includes(name)) name = "chameleon3d";
    if (stage) {
      stage.classList.toggle("character-chameleon", name === "chameleon");
      stage.classList.toggle("character-3d", name === "chameleon3d");
    }
    if (charBtn) charBtn.textContent = CHAR_LABELS[name];
    try { localStorage.setItem("milo-character", name); } catch (_) {}
  }
  if (chameleonImg) {
    // If the PNG is missing (e.g. a GitHub checkout without the binary
    // asset), fall back to the built-in CSS avatar automatically.
    chameleonImg.addEventListener("error", () => setCharacter("milo"));
  }
  // Keep the stage's state in sync even when voice-ui changes the
  // avatar directly (so the chameleon image gets the same expressions).
  const avatarEl = document.getElementById("avatar");
  if (avatarEl && stage) {
    new MutationObserver(() => { stage.dataset.miloState = avatarEl.dataset.state || "idle"; })
      .observe(avatarEl, { attributes: true, attributeFilter: ["data-state"] });
  }
  let savedChar = "chameleon3d";
  try { savedChar = localStorage.getItem("milo-character") || "chameleon3d"; } catch (_) {}
  setCharacter(savedChar);
  if (charBtn) charBtn.addEventListener("click", () => {
    const cur = stage && stage.classList.contains("character-chameleon") ? "chameleon"
      : stage && stage.classList.contains("character-3d") ? "chameleon3d" : "milo";
    setCharacter(CHARACTERS[(CHARACTERS.indexOf(cur) + 1) % CHARACTERS.length]);
  });
  // 2.5D life for the real artwork: the chameleon tilts in 3D toward the
  // child on camera (or the mouse), so it feels present without losing
  // the original drawing. The tilt lives on the wrapper; the image
  // itself keeps its per-state animations.
  const tiltEl = document.getElementById("chameleonTilt");
  let tiltX = 0, tiltY = 0, targetTiltX = 0, targetTiltY = 0;
  if (tiltEl) {
    window.addEventListener("milo:face-position", (e) => {
      if (!e.detail || !e.detail.count) return;
      targetTiltY = (0.5 - e.detail.cx) * 22;
      targetTiltX = (e.detail.cy - 0.45) * 14;
    });
    if (stage) stage.addEventListener("pointermove", (e) => {
      const r = stage.getBoundingClientRect();
      targetTiltY = ((e.clientX - r.left) / r.width - 0.5) * 18;
      targetTiltX = -((e.clientY - r.top) / r.height - 0.5) * 12;
    });
    (function tiltLoop() {
      tiltX += (targetTiltX - tiltX) * 0.08;
      tiltY += (targetTiltY - tiltY) * 0.08;
      tiltEl.style.transform = `perspective(700px) rotateX(${tiltX.toFixed(2)}deg) rotateY(${tiltY.toFixed(2)}deg)`;
      requestAnimationFrame(tiltLoop);
    })();
  }
  const caption = $("avatarCaption");
  const miloText = $("miloText");
  const toast = $("toast");
  let selectedChild = "child1";
  let selectedActivity = "chat";
  let toastTimer;

  const stateLabels = {
    idle: ["Đang chờ", "MILO đang chờ trò chuyện với bạn"],
    listening: ["Đang nghe", "MILO đang lắng nghe"],
    thinking: ["Đang suy nghĩ", "MILO đang nghĩ câu trả lời"],
    speaking: ["Đang nói", "MILO đang trò chuyện"],
    happy: ["Vui vẻ", "MILO rất vui khi gặp bạn"],
    sad: ["Đang dỗi", "MILO đang chờ bạn trả lời"]
  };

  function setState(state) {
    if (stage) stage.dataset.miloState = state;
    avatar.dataset.state = state;
    const item = stateLabels[state] || stateLabels.idle;
    statePill.querySelector("span").textContent = item[0];
    caption.textContent = item[1];
  }

  function showToast(message) {
    toast.textContent = message;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("show"), 2600);
  }

  function setReply(text, state = "speaking") {
    miloText.textContent = text;
    setState(state);
    if (typeof window.MiloSpeak === "function") {
      // Neural voice from the server (tts.js); falls back to the browser
      // voice inside MiloSpeak when no TTS engine is available.
      window.MiloSpeak(text, {
        lang: "vi-VN",
        onend: () => setState("happy"),
        onerror: () => setState("idle")
      });
    } else if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = "vi-VN";
      utterance.rate = 0.94;
      utterance.pitch = 1.08;
      utterance.onend = () => setState("happy");
      utterance.onerror = () => setState("idle");
      window.speechSynthesis.speak(utterance);
    } else {
      showToast("Trình duyệt này không hỗ trợ đọc văn bản. Bạn vẫn có thể kiểm tra giao diện.");
      setTimeout(() => setState("idle"), 1800);
    }
  }

  function selectChild(child, silent) {
    selectedChild = child;
    document.querySelectorAll(".child-card").forEach(b => b.classList.toggle("selected", b.dataset.child === child));
    const name = child === "child1" ? "Bé 1" : "Bé 2";
    $("selectedNote").textContent = `Đang chọn hồ sơ ${name}`;
    if (!silent) setReply(`Chào ${name}! MILO đã sẵn sàng chơi và học cùng bạn.`, "happy");
  }

  document.querySelectorAll(".child-card").forEach(button => {
    button.addEventListener("click", () => selectChild(button.dataset.child, false));
  });

  // Face recognition (faceid.js) switches the active profile silently
  // when it recognises one of the children; the manual cards above stay
  // as the parent's fallback/override.
  window.MiloSelectChild = (child, opts) => {
    if (child !== "child1" && child !== "child2") return;
    if (child === selectedChild) return;
    selectChild(child, !!(opts && opts.silent));
  };

  const activityReplies = {
    chat: "Mình muốn nghe một điều thật vui đã xảy ra với bạn hôm nay!",
    english: "Let's learn English! Can you say: What is your favorite color?",
    story: "Ngày xửa ngày xưa, có một chú thỏ nhỏ tìm thấy một chiếc hộp phát sáng...",
    game: "Đố bạn nhé: Con vật nào kêu meo meo và thích bắt chuột?"
  };

  document.querySelectorAll(".activity").forEach(button => {
    button.addEventListener("click", () => {
      selectedActivity = button.dataset.activity;
      document.querySelectorAll(".activity").forEach(b => b.classList.toggle("active", b === button));
      setReply(activityReplies[selectedActivity], "happy");
    });
  });

  function sendTest() {
    const value = $("testInput").value.trim();
    if (!value) {
      showToast("Bạn hãy nhập một câu trước nhé.");
      $("testInput").focus();
      return;
    }
    setState("listening");
    $("testInput").value = "";
    // G3: typed input goes through the same AI pipeline as voice.
    if (typeof window.MiloHandleSpeech === "function") {
      window.MiloHandleSpeech(value);
      return;
    }
    setTimeout(() => {
      setState("thinking");
      setTimeout(() => {
        const childName = selectedChild === "child1" ? "Bé 1" : "Bé 2";
        let reply = `MILO nghe ${childName} nói: “${value}”. Hay quá! Bạn kể thêm cho MILO nghe nhé!`;
        if (/hello|hi|xin chào/i.test(value)) reply = "Hello my friend! How are you today? Bạn đang cảm thấy thế nào?";
        if (/thank/i.test(value)) reply = "You're welcome! Rất vui được giúp bạn!";
        setReply(reply, "speaking");
      }, 650);
    }, 350);
  }

  $("sendBtn").addEventListener("click", sendTest);
  $("testInput").addEventListener("keydown", e => {
    if (e.key === "Enter") sendTest();
  });
  $("speakBtn").addEventListener("click", () => {
    if (typeof window.MiloSpeak === "function") {
      setState("speaking");
      window.MiloSpeak(miloText.textContent, {
        lang: "vi-VN",
        onend: () => setState("happy"),
        onerror: () => setState("idle")
      });
    } else if ("speechSynthesis" in window) {
      const utterance = new SpeechSynthesisUtterance(miloText.textContent);
      utterance.lang = "vi-VN";
      utterance.rate = 0.94;
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(utterance);
      setState("speaking");
      utterance.onend = () => setState("happy");
    } else showToast("Trình duyệt không hỗ trợ đọc văn bản.");
  });
  $("parentBtn").addEventListener("click", () => {
    showToast("MILO V1 – Giai đoạn 0–1.5. Camera Vision đã có; micro, AI hội thoại và lưu hồ sơ sẽ triển khai ở các giai đoạn tiếp theo.");
  });

  window.addEventListener("milo:camera-greeting", event => {
    const text = event.detail && event.detail.text;
    if (text) setReply(text, "happy");
  });

  setState("idle");
  console.info("MILO V1 G0/G1 + Camera Vision loaded. AI conversation and microphone are not connected.");
})();
