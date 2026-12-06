// MILO Diary - the daily journal UI. Every day MILO automatically
// records what the child said, what it learned, what the camera saw and
// what it read for the child. Parents can flip back through past days.
const list = document.getElementById('diaryList');
const summaryEl = document.getElementById('diarySummary');
let shownDate = new Date();

function fmt(d) {
  // Local date (YYYY-MM-DD): the server stores entries under the
  // machine's local date, so toISOString (UTC) asked for the wrong day
  // during the first 7 hours of every day in Vietnam.
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

function dayLabel(d) {
  const today = new Date();
  if (fmt(d) === fmt(today)) return 'Hôm nay';
  return d.toLocaleDateString('vi-VN', { weekday: 'long', day: 'numeric', month: 'numeric' });
}

async function loadDiary() {
  if (!list || !summaryEl) return;
  const date = fmt(shownDate);
  try {
    const child = window.MiloCurrentChild ? window.MiloCurrentChild() : 'child1';
    const [entriesRes, sumRes] = await Promise.all([
      fetch(`/api/diary/${child}?date=${date}`),
      fetch(`/api/diary/${child}/summary?date=${date}`),
    ]);
    const entries = (await entriesRes.json()).entries || [];
    const sum = (await sumRes.json()).summary || {};
    summaryEl.textContent = `${dayLabel(shownDate)}: ${sum.summary || 'chưa có gì được ghi lại.'}`;
    list.innerHTML = '';
    if (!entries.length) {
      list.innerHTML = '<li class="diary-empty">Chưa có gì trong ngày này. Trò chuyện với MILO là nhật ký tự ghi lại!</li>';
      return;
    }
    for (const e of entries) {
      const li = document.createElement('li');
      const time = new Date(e.ts * 1000).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
      li.innerHTML = `<span class="diary-kind">${e.label}</span><span class="diary-text"></span><span class="diary-time">${time}</span>`;
      li.querySelector('.diary-text').textContent = e.text;
      list.appendChild(li);
    }
  } catch (_) {
    summaryEl.textContent = 'Chưa đọc được nhật ký (server chưa chạy?).';
  }
}

function shift(days) { shownDate.setDate(shownDate.getDate() + days); loadDiary(); }
document.getElementById('diaryPrevBtn')?.addEventListener('click', () => shift(-1));
document.getElementById('diaryNextBtn')?.addEventListener('click', () => shift(1));
document.getElementById('diaryTodayBtn')?.addEventListener('click', () => { shownDate = new Date(); loadDiary(); });
document.querySelectorAll('.child-card').forEach(b => b.addEventListener('click', () => setTimeout(loadDiary, 50)));
window.MiloRefreshDiary = loadDiary;
loadDiary();
