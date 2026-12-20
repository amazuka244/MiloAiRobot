import sys, os, pathlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from robot_server import ai_provider as ai, config
ok=0; tot=0
def ck(n,c):
    global ok,tot; tot+=1; ok+=bool(c); print(('PASS' if c else 'FAIL'),n)
ck('server 1.3.20', config.SERVER_VERSION=='1.3.20')
root=pathlib.Path(__file__).resolve().parents[2]
deep=(root/'firmware/robot_mini_modular/deep_sleep.cpp').read_text()
talk=(root/'firmware/robot_mini_modular/talk_client.cpp').read_text()
http=(root/'server_modular/robot_server/http_api.py').read_text()
ck('RTC pullup GPIO0 bat', 'rtc_gpio_pullup_en' in deep and 'rtc_gpio_pulldown_dis' in deep)
ck('cho GPIO0 cao on dinh', 'highSince' in deep and '300' in deep)
ck('ext0 muc thap BOOT', 'esp_sleep_enable_ext0_wakeup' in deep)
ck('moi X-Sleeping=1 dat co', 'if (nowSleeping) deepSleepPending = true' in talk)
ck('chunk bao sleeping dung gui', 'Chunk bao dang ngu' in talk and 'streamFailed = true' in talk)
ck('server chunk header X-Sleeping', '"sleeping": sleeping' in http)
ai.SLEEPING.add('devZ'); ck('trang thai ngu giu', ai.is_sleeping('devZ'))
print(f'{ok}/{tot}'); sys.exit(0 if ok==tot else 1)
