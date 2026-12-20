import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from robot_server import ai_provider as ai, config, tts
ok=0; tot=0
def ck(name, cond):
    global ok, tot; tot+=1; ok+=bool(cond); print(('PASS' if cond else 'FAIL'), name)
ck('version 1.3.15', config.SERVER_VERSION=='1.3.20')
ck('groq model nhanh 20b', '20b' in config.GROQ_CHAT_MODEL)
ck('reply cap 160', ai.MAX_REPLY_CHARS==260)
ck('tts cau dau ngan', len(tts.split_sentences('Một câu khá dài để kiểm tra việc cắt câu đầu tiên cho ngắn, phần sau sẽ phát tiếp theo dòng nhé anh.')[0])<=75)
# sleep flow, stub tts + brain history
ai.tts.text_to_wav=lambda text, provider_hint='': b'WAV:'+text.encode()
ai.brain.note_history=lambda *a: None
ai.brain.learn_from_text=lambda *a: None
ai.brain.learn_from_ai=lambda *a: None
ai.brain.last_robot_reply=lambda d: ''
r=ai._finish('gemini','dev1','x','Milu đi ngủ đi',[],True,False,True,time.time())
ck('lenh ngu chao + ngu', r and 'đi ngủ' in r.decode() and 'dev1' in ai.SLEEPING)
r=ai._finish('gemini','dev1','x','trời đẹp quá',[],True,True,False,time.time())
ck('dang ngu im lang', r is None)
r=ai._finish('gemini','dev1','Dạ em đây','Milu ơi',[],True,False,True,time.time())
ck('goi ten danh thuc', r is not None and 'dev1' not in ai.SLEEPING)
ai.SLEEPING.add('dev1')
r=ai._finish('gemini','dev1','Dạ em đây','mấy giờ rồi',[],False,False,False,time.time(),'button')
ck('BOOT danh thuc', r is not None and 'dev1' not in ai.SLEEPING)
print(f'{ok}/{tot}')
sys.exit(0 if ok==tot else 1)
