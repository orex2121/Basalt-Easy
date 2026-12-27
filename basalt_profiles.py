"""Per-model settings shared by the Basalt launcher and settings window."""
import json, math, os, tempfile
from pathlib import Path

PROFILE_FILE='basalt_model_settings.json'
QWEN4='Qwen4-35B-A3B-NVFP4'
KV={
 'Qwen3.8-Flash-Next':('fp16','int8','nvfp4','q4_0','k8v4','k8v5'),
 'DeepSeek-V4.1-Flash':('fp8','fp16'),
 'Qwen3.8-27B':('fp16','int8','nvfp4','k8v5'),
 QWEN4:('fp16','int8','nvfp4','q4_0','k8v4','k8v5'),
 'Qwen3.6-35B-A3B':('fp16','int8','nvfp4','k8v5'),
 'Hy4-flash':('fp16','fp8'),
 'Inkling-2-Mini':('fp16','fp8','int8','nvfp4'),
 'ERNIE-5.5-Flash':('fp8','fp16'),
 'Gemma-4-12B':('fp16','fp8'),
 'Gemma-4-26B-A4B':('fp16','fp8'),
 'Gemma-4-31B':('fp16','fp8'),
}
VISION={'Qwen3.8-Flash-Next','DeepSeek-V4.1-Flash','Qwen3.8-27B',QWEN4,'Qwen3.6-35B-A3B','Hy4-flash','Inkling-2-Mini','Gemma-4-26B-A4B','Gemma-4-31B'}
VIDEO={'Qwen3.8-Flash-Next','Qwen3.8-27B',QWEN4,'Qwen3.6-35B-A3B'}
PLE={QWEN4,'DeepSeek-V4.1-Flash','Hy4-flash'}
SINGLE={'ERNIE-5.5-Flash','GLM-5.3-Flash'}

def options_for(name, metadata=None, known=True):
    metadata=metadata or {}
    cap=metadata.get('maxContext')
    if not isinstance(cap,int) or isinstance(cap,bool) or cap<=0: cap=None
    result={
      'max-context':('Контекст', 'Максимум токенов в запросе и ответе вместе. Большой контекст требует больше памяти.', 'int', '65536', (1,cap)),
      'vram-reserve-mib':('Резерв видеопамяти, МиБ', 'Память GPU, которую Basalt оставляет для системы и других приложений.', 'int', '2048', (0,None)),
      'ram-reserve-mib':('Резерв оперативной памяти, МиБ', 'Объём RAM, который сервер старается оставить свободным.', 'int', '2048', (0,None)),
      'temperature':('Температура', 'Влияет на случайность ответа: 0 — выбор наиболее вероятного токена. Запрос клиента может переопределить значение.', 'float', '1.0', (0,None)),
      'top-p':('Top-p', 'Ограничивает выбор токенов по суммарной вероятности; значение 1 отключает ограничение.', 'float', '0.95', (0,1)),
      'fit-max-tokens':('Подгонять длину ответа', 'Уменьшает max_tokens до оставшегося контекста вместо ошибки; ответ может стать короче.', 'bool', 'true', None),
    }
    if not known:
        result['vision']=('Обработка изображений', 'Включайте только для модели с поддержкой изображений.', 'choice', 'dynamic', ('off','dynamic'))
        return result
    if name in KV: result['kv']=('Формат KV-кеша', 'int8 и другие форматы экономят память; поддержка и влияние на точность зависят от модели.', 'choice', KV[name][0], KV[name])
    if name in VISION: result['vision']=('Обработка изображений', 'dynamic включает обработку на GPU; off отключает. Для видео также требуется FFmpeg.', 'choice', 'dynamic', ('off','dynamic'))
    if name in PLE: result['ple-io']=('Таблица n-грамм', 'ram может ускорить чтение, но занимает оперативную память; direct читает с диска.', 'choice', 'ram', ('direct','ram'))
    if name==QWEN4: result['drafter']=('Ускоритель генерации', 'DFlash 2 и MTP дают разную скорость; сравните на своих запросах.', 'choice', 'dflash2', ('dflash2','mtp'))
    if name not in SINGLE: result['max-running']=('Одновременные запросы', 'Дополнительные слоты требуют памяти. Лишние запросы ждут в очереди.', 'int', '2', (1,64))
    if name in VIDEO: result['video-max-tokens']=('Бюджет токенов видео', 'Максимум токенов на кадры одного видео. Больший бюджет занимает больше контекста.', 'int', '24576', (64,262144))
    return result

def validate(key, value, spec):
    _,_,kind,_,limits=spec
    if kind=='bool':
        if not isinstance(value,bool): raise ValueError(f'{key}: требуется логическое значение.')
        return value
    if kind=='choice':
        if value not in limits: raise ValueError(f'{key}: выберите значение из списка.')
        return value
    try:
        if isinstance(value,bool): raise ValueError()
        if kind=='int' and isinstance(value,float) and not value.is_integer(): raise ValueError()
        value=int(value) if kind=='int' else float(value)
    except (ValueError,TypeError,OverflowError): raise ValueError(f'{key}: введите число.') from None
    if not math.isfinite(value): raise ValueError(f'{key}: введите конечное число.')
    lo,hi=limits
    if (lo is not None and value<lo) or (hi is not None and value>hi) or (key=='top-p' and value==0):
        raise ValueError(f'{key}: значение вне допустимого диапазона.')
    return value

def read_profiles(root):
    path=Path(root)/PROFILE_FILE
    if not path.exists(): return {'version':1,'models':{}}
    data=json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(data,dict) or data.get('version')!=1 or not isinstance(data.get('models'),dict):
        raise ValueError('Неверный формат '+PROFILE_FILE)
    return data

def write_profiles(root, data):
    path=Path(root)/PROFILE_FILE
    temp=None
    try:
        with tempfile.NamedTemporaryFile('w',encoding='utf-8',newline='\n',dir=path.parent,delete=False) as file:
            temp=file.name
            json.dump(data,file,ensure_ascii=False,indent=2); file.write('\n')
        os.replace(temp,path)
    finally:
        if temp and os.path.exists(temp): os.unlink(temp)

def apply_profile(entry, name, profiles, metadata=None, known=True):
    profile=profiles['models'].get(name)
    if profile is None: return dict(entry)
    if not isinstance(profile,dict) or not isinstance(profile.get('set',{}),dict) or not isinstance(profile.get('unset',[]),list):
        raise ValueError('Неверный профиль настроек модели '+name)
    specs=options_for(name,metadata,known)
    result=dict(entry)
    for key in profile.get('unset',[]):
        if key in specs: result.pop(key,None)
    for key,value in profile.get('set',{}).items():
        if key in specs: result[key]=validate(key,value,specs[key])
        else: print('Пропущена неподдерживаемая настройка',key,'для',name,flush=True)
    return result
