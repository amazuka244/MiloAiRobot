import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from robot_server import ai_provider as ai, config, stream_in, wake
ok=0; tot=0
def ck(name, cond):
    global ok, tot; tot+=1; ok+=bool(cond); print(('PASS' if cond else 'FAIL'), name)
ck('version 1.3.18', config.SERVER_VERSION=='1.3.20')
ai.tts.text_to_wav=lambda text, provider_hint='': b'WAV:'+text.encode()
ai.brain.note_history=lambda *a: None
ai.brain.learn_from_text=lambda *a: None
ai.brain.learn_from_ai=lambda *a: None
ai.brain.last_robot_reply=lambda d: ''
# Reproduce log 20/12: sleep in window, next utterance in_window + wake_check tat
r=ai._finish('gemini','devS','x','00:00 đi ngủ đi',[],False,True,False,time.time(),'wake')
ck('lenh ngu trong cua so', r and ai.is_sleeping('devS'))
r=ai._finish('gemini','devS','Dạ giám đốc','00:00',[],False,True,False,time.time(),'wake')
ck('dang ngu + trong cua so + khong ten -> im, khong gia BOOT', r is None and ai.is_sleeping('devS'))
r=ai._finish('gemini','devS','Dạ','trời đẹp',[],False,False,False,time.time(),None)
ck('nguon khong ro -> im', r is None and ai.is_sleeping('devS'))
r=ai._finish('gemini','devS','Dạ','Milo ơi mấy giờ',[],True,False,False,time.time(),'wake')
ck('goi ten ro (Milo) -> day', r is not None and not ai.is_sleeping('devS'))
ai.SLEEPING.add('devS')
r=ai._finish('gemini','devS','Dạ','mấy giờ rồi',[],False,False,False,time.time(),'button')
ck('BOOT ro -> day', r is not None and not ai.is_sleeping('devS'))
# chunk source consistency + duplicate seq
pcm=b'\x01\x00'*6400
info,err=stream_in.add_chunk('devC',0,pcm,wake_check=False,session_key='s1',talk_source='button')
ck('chunk button', err is None and not info['duplicate'])
info,err=stream_in.add_chunk('devC',0,pcm,wake_check=False,session_key='s1',talk_source='button')
ck('chunk trung seq idempotent', err is None and info['duplicate'] and info['chunks']==1)
info,err=stream_in.add_chunk('devC',1,pcm,wake_check=True,session_key='s1',talk_source='wake')
ck('chunk lech nguon', err is None)
pcm2,wc,sid,err,src=stream_in.finish('devC')
ck('lech nguon ha wake, khong gia BOOT', err is None and src=='wake' and wc)
print(f'{ok}/{tot}'); sys.exit(0 if ok==tot else 1)
