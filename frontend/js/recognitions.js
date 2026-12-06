// MILO Recognition History - what MILO saw, kept so parents can look
// back at it. Every OCR read saves the photo + the recognised text;
// camera "seen" events are saved as text. Photos stay on this machine
// only (data/recognitions/), never uploaded anywhere.
const recogList = document.getElementById('recogList');
const recogSummaryEl = document.getElementById('recogSummary');
let recogDate = new Date();

function recogFmt(d) {
  // Local date (YYYY-MM-DD): the server stores entries under the
  // machine's local date, so toISOString (UTC) asked for the wrong day
  // during the first 7 hours of every day in Vietnam and the history
  // looked empty even when it was not.
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

function recogDayLabel(d) {
  const today = new Date();
  if (recogFmt(d) === recogFmt(today)) return 'Hôm nay';
  return d.toLocaleDateString('vi-VN', { weekday: 'long', day: 'numeric', month: 'numeric' });
}

async function loadRecognitions() {
  if (!recogList || !recogSummaryEl) return;
  const date = recogFmt(recogDate);
  try {
    const child = window.MiloCurrentChild ? window.MiloCurrentChild() : 'child1';
    const res = await fetch(`/api/recognitions/${child}?date=${date}`);
    const entries = (await res.json()).entries || [];
    recogSummaryEl.textContent = entries.length
      ? `${recogDayLabel(recogDate)}: MILO đã nhận diện ${entries.length} lần. Bấm vào ảnh để xem to.`
      : `${recogDayLabel(recogDate)}: chưa nhận diện được gì.`;
    recogList.innerHTML = '';
    if (!entries.length) {
      recogList.innerHTML = '<li class="diary-empty">Chưa có gì trong ngày này. Đưa sách ra trước camera rồi bấm “Đọc chữ” là ảnh + chữ tự lưu vào đây — hoặc lưu hồ sơ khuôn mặt để MILO ghi lại mỗi lần nhận ra người quen!</li>';
      return;
    }
    for (const e of entries) {
      const li = document.createElement('li');
      li.className = 'recog-item';
      const time = new Date(e.ts * 1000).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
      const thumb = e.image
        ? `<a href="${e.image}" target="_blank" rel="noopener"><img class="recog-thumb" src="${e.image}" alt="Ảnh MILO đã nhận diện"></a>`
        : '';
      li.innerHTML = `${thumb}<span class="diary-kind">${e.label}</span><span class="diary-text"></span><span class="diary-time">${time}</span>`;
      li.querySelector('.diary-text').textContent = e.text;
      recogList.appendChild(li);
    }
  } catch (_) {
    recogSummaryEl.textContent = 'Chưa đọc được lịch sử nhận diện (server chưa chạy?).';
  }
}

function recogShift(days) { recogDate.setDate(recogDate.getDate() + days); loadRecognitions(); }
document.getElementById('recogPrevBtn')?.addEventListener('click', () => recogShift(-1));
document.getElementById('recogNextBtn')?.addEventListener('click', () => recogShift(1));
document.getElementById('recogTodayBtn')?.addEventListener('click', () => { recogDate = new Date(); loadRecognitions(); });
document.querySelectorAll('.child-card').forEach(b => b.addEventListener('click', () => setTimeout(loadRecognitions, 50)));
window.MiloRefreshRecognitions = loadRecognitions;
loadRecognitions();
