"""1.3.20: tinh cach chu dong noi tiep, cam hoi lai trong.

Richard 20/12: "tra loi phai tu noi tiep luon, khong phai hoi lai
nua" (log: day tieng Anh ma cu hoi "chu de nao a?").
"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from robot_server import ai_provider as ai, brain, config
ok = 0; tot = 0
def ck(name, cond):
    global ok, tot; tot += 1; ok += bool(cond)
    print(('PASS' if cond else 'FAIL'), name)

ck('version 1.3.20', config.SERVER_VERSION == '1.3.20')
p = brain.rules()['personality']
ck('personality bat tu noi tiep chu dong', 'TỰ NÓI TIẾP CHỦ ĐỘNG' in p)
ck('personality cam hoi lai trong', 'CẤM kết thúc bằng câu hỏi lại trống' in p)
ck('personality day tieng Anh dua cau mau', 'câu mẫu' in p and 'lặp theo' in p)
ck('personality khong con ep dung 1 cau', 'ĐÚNG 1 câu' not in p)
ck('default rules khop brain_rules', brain.DEFAULT_RULES['personality'] == p)
ck('reply cap du 2-3 cau', ai.MAX_REPLY_CHARS == 260)

# Chot chan cung: cat cau hoi lai trong o cuoi
ck('cat "can giup gi nua"',
   ai._strip_empty_askback('Hôm nay trời đẹp ạ. Anh cần em giúp gì nữa không?')
   == 'Hôm nay trời đẹp ạ.')
ck('cat "chu de nao"',
   ai._strip_empty_askback('Dạ em dạy tiếng Anh ạ. Anh muốn học chủ đề nào ạ?')
   == 'Dạ em dạy tiếng Anh ạ.')
ck('ca cau chi hoi trong -> cau moi noi tiep',
   'nói tiếp' in ai._strip_empty_askback('Anh cần em giúp gì ạ?'))
ck('cau hoi cu the duoc giu',
   ai._strip_empty_askback('Câu mẫu là I am happy. Anh lặp theo em nhé, I am happy?')
   .endswith('I am happy?'))
ck('khong hoi trong -> nguyen van',
   ai._strip_empty_askback('Bây giờ là 12 giờ trưa ạ. Em hát một bài nhé.')
   == 'Bây giờ là 12 giờ trưa ạ. Em hát một bài nhé.')

# Tich hop _finish: day tieng Anh tu noi tiep, khong hoi lai
ai.tts.text_to_wav = lambda text, provider_hint='': b'WAV:' + text.encode()
ai.brain.note_history = lambda *a: None
ai.brain.learn_from_text = lambda *a: None
ai.brain.learn_from_ai = lambda *a: None
ai.brain.last_robot_reply = lambda d: ''
r = ai._finish('gemini', 'devP',
               'Mình bắt đầu luôn nhé. Câu mẫu: I am happy, nghĩa là tôi vui. '
               'Anh lặp theo em nào, I am happy.',
               'dạy anh tiếng Anh', [], False, True, False, time.time(), 'wake')
ck('day tieng Anh giu cau mau + moi lap theo',
   r is not None and b'I am happy' in r and 'lặp theo'.encode() in r)
r = ai._finish('gemini', 'devP',
               'Dạ em nghe đây. Anh muốn em giúp gì nữa không?',
               'Milu ơi', [], True, False, True, time.time(), 'wake')
ck('_finish cat hoi lai trong', r is not None and 'giúp gì'.encode() not in r)

print(f'{ok}/{tot} PASS')
sys.exit(0 if ok == tot else 1)
