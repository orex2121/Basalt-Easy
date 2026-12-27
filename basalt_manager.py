import hashlib, json, os, re, shutil, socket, ssl, subprocess, sys, threading, time, tomllib, urllib.parse, urllib.request, uuid, zipfile
from pathlib import Path
import basalt_profiles

ROOT = Path(__file__).resolve().parent
API = 'https://api.github.com/repos/jesdga95/basalt/releases/latest'
REPO = 'https://github.com/jesdga95/basalt.git'
PORTABLE_PY = ROOT / '.runtime' / 'python' / 'python.exe'
PY = PORTABLE_PY if PORTABLE_PY.exists() else ROOT / '.venv' / 'Scripts' / 'python.exe'
MODELS = {
 'Qwen3.8-Flash-Next': ('jesdga/Qwen3.8-Flash-Next-Basalt','', 'int8', True),
 'DeepSeek-V4.1-Flash': ('jesdga/DeepSeek-V4.1-Flash-1017-Basalt','', 'fp8', True),
 'Qwen3.8-27B': ('jesdga/Qwen3.8-27B-Basalt','', 'int8', True),
 'Qwen4-35B-A3B-NVFP4': ('jesdga/Qwen4-35B-A3B-Basalt','', 'int8', True),
 'Qwen3.6-35B-A3B': ('jesdga/Qwen3.6-35B-A3B-Basalt','', 'int8', True),
 'Hy4-flash': ('jesdga/Hy4-flash-Basalt','', 'fp16', True),
 'Inkling-2-Mini': ('jesdga/Inkling-2-Mini-Basalt','', 'fp16', True),
 'ERNIE-5.5-Flash': ('florian862-art/ERNIE-5.5-Flash-Preview-Basalt','', 'fp8', False),
 'Gemma-4-12B': ('jesdga/Gemma-4-Basalt','Gemma-4-12B', 'fp8', False),
 'Gemma-4-26B-A4B': ('jesdga/Gemma-4-Basalt','Gemma-4-26B', 'fp8', True),
 'Gemma-4-31B': ('jesdga/Gemma-4-Basalt','Gemma-4-31B', 'fp8', True),
 'GLM-5.3-Flash': (None,'GLM5.3-Flash', 'fp16', False),
}
MODEL_ALIASES = {'Qwen4-35B-A3B': 'Qwen4-35B-A3B-NVFP4'}

def model_catalog():
    path=ROOT/'docs'/'models'/'models.json'
    try:
        data=json.loads(path.read_text(encoding='utf-8-sig'))
        if not isinstance(data,dict) or not isinstance(data.get('models'),list): raise ValueError('нет списка models')
        return data['models']
    except (OSError,ValueError,TypeError) as e:
        print('Каталог моделей установленного выпуска недоступен:',e,flush=True)
        return []

def safe_model_id(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,99}',value): return False
    if value.endswith('.') or value.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}: return False
    return True

def custom_models():
    folder=ROOT/'models'
    if not folder.exists(): return {}
    known=[name.replace('-NVFP4','').lower() for name in MODELS]
    result={}
    for path in folder.glob('*.basalt'):
        stem=path.stem
        if not path.is_file() or not safe_model_id(stem) or any(stem.lower().startswith(x) for x in known): continue
        result['Custom--'+stem]=path
    return result

def add_custom_models():
    folder=ROOT/'models'
    if folder.is_dir():
        unsupported=sorted((p for p in folder.iterdir() if p.is_file() and p.suffix.lower() != '.basalt'),key=lambda p:p.name.casefold())
        if unsupported:
            color=False
            if sys.platform=='win32' and sys.stdout.isatty():
                import ctypes
                handle=ctypes.windll.kernel32.GetStdHandle(-11)
                mode=ctypes.c_ulong()
                color=bool(ctypes.windll.kernel32.GetConsoleMode(handle,ctypes.byref(mode)) and ctypes.windll.kernel32.SetConsoleMode(handle,mode.value | 4))
            prefix='\033[93m' if color else ''
            suffix='\033[39m' if color else ''
            print(prefix+'Файлы пропущены: для запуска модели через Basalt нужен совместимый файл .basalt. Переименование файла не конвертирует модель:')
            for path in unsupported: print('  ',path.name)
            if suffix: print(suffix,end='',flush=True)
    models=custom_models()
    for name in models:
        target=ROOT/('__ModelsFolder--'+name[len('Custom--'):]+'.bat')
        if target.exists():
            print('Уже существует:',target.name); continue
        contents=('@echo off\r\nchcp 65001 >nul\r\ncd /d "%~dp0"\r\n'
          'set "PYTHONUTF8=1"\r\nset "PYTHONNOUSERSITE=1"\r\nset "PYTHONHOME="\r\nset "PYTHONPATH="\r\n'
          'set "BASALT_PY=%~dp0.runtime\\python\\python.exe"\r\n'
          'if not exist "%BASALT_PY%" set "BASALT_PY=%~dp0.venv\\Scripts\\python.exe"\r\n'
          'if not exist "%BASALT_PY%" (echo Run _Install.bat first. & pause & exit /b 1)\r\n'
          f'"%BASALT_PY%" "%~dp0basalt_manager.py" run "{name}"\r\npause\r\n')
        with target.open('x',encoding='ascii',newline='') as f: f.write(contents)
        print('Создан:',target.name)
    if not models: print('Кастомные модели в папке models не найдены.')

def sync_model_launchers():
    entries=model_catalog()
    if not entries: return
    existing={p.name.casefold() for p in ROOT.iterdir()}
    created=[]
    for model in entries:
        if not isinstance(model,dict): continue
        model_id=model.get('id')
        if not safe_model_id(model_id):
            print('Пропущен неподходящий идентификатор модели:',repr(model_id),flush=True); continue
        launch_id=MODEL_ALIASES.get(model_id,model_id)
        filename=launch_id+'.bat'
        if filename.casefold() in existing: continue
        contents=('@echo off\r\nchcp 65001 >nul\r\ncd /d "%~dp0"\r\n'
            'set "PYTHONUTF8=1"\r\nset "PYTHONNOUSERSITE=1"\r\nset "PYTHONHOME="\r\nset "PYTHONPATH="\r\n'
            'set "BASALT_PY=%~dp0.runtime\\python\\python.exe"\r\n'
            'if not exist "%BASALT_PY%" set "BASALT_PY=%~dp0.venv\\Scripts\\python.exe"\r\n'
            'if not exist "%BASALT_PY%" (echo Run _Install.bat first. & pause & exit /b 1)\r\n'
            f'"%BASALT_PY%" "%~dp0basalt_manager.py" run "{launch_id}"\r\npause\r\n')
        try:
            with (ROOT/filename).open('x',encoding='ascii',newline='') as f: f.write(contents)
        except FileExistsError:
            continue
        except OSError as e:
            print('Не удалось создать файл запуска',filename,':',e,flush=True); continue
        existing.add(filename.casefold()); created.append(filename)
    if created: print('Добавлены файлы запуска: '+', '.join(created),flush=True)
    else: print('Новых файлов запуска в каталоге установленной версии нет.',flush=True)

def catalog_model(name):
    if not safe_model_id(name): return None
    return next((entry for entry in model_catalog() if isinstance(entry,dict) and entry.get('id')==name),None)

def catalog_repo(entry):
    value=entry.get('pack')
    if not isinstance(value,str): return None
    u=urllib.parse.urlsplit(value)
    if u.scheme!='https' or u.netloc.lower()!='huggingface.co' or u.query or u.fragment: return None
    parts=u.path.strip('/').split('/')
    if len(parts)!=2 or not all(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,95}',p) for p in parts): return None
    return '/'.join(parts)

def command(args, **kw):
    print('>', ' '.join(map(str,args)), flush=True)
    subprocess.run([str(x) for x in args], check=True, **kw)

def https_context():
    if sys.platform != 'win32': return ssl.create_default_context()
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    roots=[ssl.DER_cert_to_PEM_cert(cert) for cert,encoding,trust in ssl.enum_certificates('ROOT')
           if encoding=='x509_asn' and (trust is True or '1.3.6.1.5.5.7.3.1' in trust)]
    if not roots: raise RuntimeError('В Windows нет доверенных корневых сертификатов для проверки HTTPS.')
    ctx.load_verify_locations(cadata=''.join(roots))
    return ctx

def get_json(url):
    req = urllib.request.Request(url, headers={'User-Agent':'Basalt-Windows-Setup','Accept':'application/vnd.github+json'})
    with urllib.request.urlopen(req, timeout=60, context=https_context()) as response:
        return json.load(response)

def installed_version():
    exe=ROOT/'bin'/'basalt.exe'
    if not exe.exists(): return 'не установлена'
    p=subprocess.run([str(exe),'--version'], capture_output=True, text=True, errors='replace',env=runtime_env())
    return (p.stdout or p.stderr).strip() if p.returncode == 0 else 'не определена'

def version_key(value):
    match=re.fullmatch(r'v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+[0-9A-Za-z.-]+)?(?:\s+\([0-9a-fA-F]{7,64}\))?', value.strip())
    if not match:
        raise ValueError(f'Не удалось определить версию «{value}». Обновление остановлено.')
    major,minor,patch,prerelease=match.groups()
    parts=[]
    if prerelease:
        for item in prerelease.split('.'):
            if item.isdigit() and len(item)>1 and item.startswith('0'):
                raise ValueError(f'Некорректная версия «{value}». Обновление остановлено.')
            parts.append((0,int(item)) if item.isdigit() else (1,item))
    return (int(major),int(minor),int(patch),0 if prerelease else 1,tuple(parts))

def prepare_env(package):
    if not PORTABLE_PY.exists() or PY != PORTABLE_PY: raise RuntimeError('Отсутствует переносимый Python. Запустите _Install.bat.')
    env=runtime_env()
    cache=ROOT/'.setup-cache'; cache.mkdir(exist_ok=True)
    temp=cache/'tmp'; temp.mkdir(exist_ok=True)
    env.update({'PIP_CACHE_DIR':str(cache/'pip'),'TEMP':str(temp),'TMP':str(temp)})
    requirements=package/'requirements.txt'
    project=package/'pyproject.toml'
    if requirements.is_file(): deps=['-r',requirements]
    elif project.is_file():
        with project.open('rb') as f: deps=tomllib.load(f).get('project',{}).get('dependencies')
        if not isinstance(deps,list) or not deps or not all(isinstance(x,str) and x.strip() for x in deps):
            raise RuntimeError('В pyproject.toml отсутствует корректный список зависимостей Basalt.')
    else: raise RuntimeError('В выпуске нет requirements.txt или pyproject.toml; формат выпуска изменился.')
    command([PY,'-m','pip','install',*deps,'huggingface_hub','hf_xet','nvidia-cuda-runtime>=13,<14','nvidia-cublas>=13,<14'],env=env)
    command([PY,'-m','pip','check'],env=env)
    command([PY,'-c','import tkinter, numpy, huggingface_hub, hf_xet'],env=env)

def get_file(url, destination, asset=None):
    req=urllib.request.Request(url,headers={'User-Agent':'Basalt-Windows-Setup'})
    with urllib.request.urlopen(req,timeout=120,context=https_context()) as source, destination.open('wb') as out:
        shutil.copyfileobj(source,out,1024*1024)
    if asset and destination.stat().st_size != asset['size']:
        raise RuntimeError('Размер файла не совпадает с данными сервера.')
    digest=(asset or {}).get('digest') or ''
    if digest.startswith('sha256:'):
        sha=hashlib.sha256()
        with destination.open('rb') as f:
            for block in iter(lambda:f.read(1024*1024),b''): sha.update(block)
        if sha.hexdigest()!=digest[7:]: raise RuntimeError('SHA-256 файла не совпадает с данными сервера.')

def extract_zip(archive, destination):
    with zipfile.ZipFile(archive) as z:
        for entry in z.infolist():
            if not (destination/entry.filename).resolve().is_relative_to(destination.resolve()):
                raise RuntimeError('Недопустимый путь в архиве.')
        z.extractall(destination)

def prepare_ffmpeg(work):
    target=ROOT/'.runtime'/'ffmpeg'
    if target.exists() and all(list(target.rglob(p)) for p in ('avformat-*.dll','avcodec-*.dll','avutil-*.dll','swscale-*.dll')):
        return
    release=get_json('https://api.github.com/repos/BtbN/FFmpeg-Builds/releases/tags/latest')
    asset=next((x for x in release['assets'] if re.fullmatch(r'ffmpeg-n[6789](?:\.[0-9]+)?-latest-win64-gpl-shared-[0-9.]+\.zip',x['name'])),None)
    if not asset: raise RuntimeError('Не найден совместимый выпуск FFmpeg Shared для Windows.')
    print('Скачивание переносимого FFmpeg:',asset['name'],flush=True)
    archive=work/'ffmpeg.zip'
    get_file(asset['browser_download_url'],archive,asset)
    extracted=work/'ffmpeg'; extract_zip(archive,extracted)
    libraries=list(extracted.rglob('avformat-*.dll'))
    if not libraries: raise RuntimeError('В архиве FFmpeg отсутствуют DLL.')
    if target.exists(): raise RuntimeError('Неполная папка .runtime/ffmpeg. Переименуйте её и повторите установку.')
    libraries[0].parent.rename(target)

def prepare_vc_runtime(work):
    target=ROOT/'.runtime'/'vc'
    needed={'msvcp140.dll','msvcp140_atomic_wait.dll','vcruntime140.dll','vcruntime140_1.dll'}
    if target.exists() and all((target/name).exists() for name in needed): return
    info=get_json('https://pypi.org/pypi/msvc-runtime/json')
    wheel=next((x for x in info['urls'] if x['filename'].endswith('-cp313-cp313-win_amd64.whl')),None)
    if not wheel: raise RuntimeError('Не найден пакет библиотек Visual C++ для Python 3.13 x64.')
    print('Скачивание библиотек Visual C++ в папку сборки...',flush=True)
    archive=work/'msvc.whl'
    get_file(wheel['url'],archive,{'size':wheel['size'],'digest':'sha256:'+wheel['digests']['sha256']})
    stage=work/'vc'; stage.mkdir()
    with zipfile.ZipFile(archive) as z:
        for item in z.infolist():
            name=Path(item.filename).name.lower()
            if re.fullmatch(r'(?:msvcp|vcruntime)140[^/]*\.dll',name) and not (stage/name).exists():
                with z.open(item) as source, (stage/name).open('wb') as out: shutil.copyfileobj(source,out)
    if not all((stage/name).exists() for name in needed): raise RuntimeError('В пакете отсутствуют необходимые библиотеки Visual C++.')
    if target.exists(): raise RuntimeError('Неполная папка .runtime/vc. Переименуйте её и повторите установку.')
    stage.rename(target)

def install(update=False):
    release=get_json(API)
    version=release['tag_name']
    current=installed_version()
    print(f'Текущая версия: {current}\nДоступная версия: {version}')
    if update:
        current_key, available_key=version_key(current), version_key(version)
        if available_key == current_key:
            print('Установлена последняя версия. Обновление не требуется.')
            sync_model_launchers(); return
        if available_key < current_key:
            print('Установленная версия новее доступного выпуска. Обновление не выполняется.')
            sync_model_launchers(); return
        if input('Доступна более новая версия. Обновить Basalt? [y/N]: ').strip().lower() not in ('y','yes','д','да'):
            print('Обновление отменено.'); return
    with socket.socket() as s:
        if s.connect_ex(('127.0.0.1',8080)) == 0:
            raise RuntimeError('Порт 8080 занят. Закройте Basalt и повторите установку или обновление.')
    asset=next((x for x in release['assets'] if x['name'].endswith('-windows-x64.zip')),None)
    if not asset: raise RuntimeError('В релизе отсутствует архив Windows x64.')
    work=ROOT/('basalt-stage-'+uuid.uuid4().hex)
    work.mkdir()
    try:
        archive=work/'release.zip'
        print('Скачивание официального выпуска:',asset['name'],flush=True)
        get_file(asset['browser_download_url'],archive,asset)
        extract_zip(archive,work/'unpack')
        choices=[p.parent.parent for p in (work/'unpack').rglob('basalt.exe') if p.parent.name.lower()=='bin']
        if len(choices)!=1: raise RuntimeError('Не найден единственный bin/basalt.exe в архиве выпуска. Формат выпуска изменился.')
        package=choices[0]
        prepare_env(package)
        prepare_ffmpeg(work)
        prepare_vc_runtime(work)
        backup=work/'backup'; backup.mkdir()
        changed=[]
        try:
            for name in ('bin','serve','tools','data','docs','requirements.txt','pyproject.toml','uv.lock','release.json','README.md','LICENSE','THIRD_PARTY_LICENSES'):
                new=package/name; target=ROOT/name
                if not new.exists(): continue
                if name=='README.md' and target.exists(): continue
                had=target.exists()
                if had: target.rename(backup/name)
                try: new.rename(target)
                except Exception:
                    if had: (backup/name).rename(target)
                    raise
                changed.append((target,had))
        except Exception:
            for target,had in reversed(changed):
                if target.is_dir(): shutil.rmtree(target)
                else: target.unlink()
                if had: (backup/target.name).rename(target)
            raise
        (ROOT/'.basalt-release').write_text(version+'\n',encoding='utf-8')
        source=ROOT/'basalt-source'
        if not source.exists():
            try:
                srczip=work/'source.zip'
                get_file(f'https://github.com/jesdga95/basalt/archive/refs/tags/{version}.zip',srczip)
                unpacked=work/'source'; extract_zip(srczip,unpacked)
                folders=[p for p in unpacked.iterdir() if p.is_dir()]
                if len(folders)!=1: raise RuntimeError('Неверная структура архива исходников.')
                folders[0].rename(source)
            except Exception as e: print('Не удалось скачать архив исходников:',e)
        else: print('Существующая папка basalt-source сохранена без изменений.')
        (ROOT/'models').mkdir(exist_ok=True)
        config=ROOT/'basalt_config.json'
        if not config.exists():
            data={'version':2,'models':[{'model':'models/Qwen4-35B-A3B-NVFP4.basalt','gpu':'0','kv':'int8','max-context':65536,'vision':'dynamic'}],'server':{'host':'127.0.0.1','port':8080}}
            config.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        sync_model_launchers()
        print('Установка завершена:',version,'; модели не скачивались. Конфигурация и модели сохранены.')
    finally:
        shutil.rmtree(work,ignore_errors=True)

def runtime_env():
    env=os.environ.copy()
    dirs=[str(ROOT/'.runtime'/'vc'),str(ROOT/'.runtime'/'python'),str(ROOT/'.runtime'/'python'/'Scripts')]
    env.pop('PYTHONHOME',None); env.pop('PYTHONPATH',None)
    env['PYTHONNOUSERSITE']='1'
    env['PYTHONUTF8']='1'
    site=(ROOT/'.runtime'/'python' if PY==PORTABLE_PY else ROOT/'.venv')/'Lib'/'site-packages'/'nvidia'
    if site.exists():
        dirs += list(dict.fromkeys(str(p.parent) for p in site.rglob('*.dll')))
    ffmpeg=ROOT/'.runtime'/'ffmpeg'
    if ffmpeg.exists(): dirs.insert(0,str(ffmpeg))
    env['PATH']=os.pathsep.join(dirs+[env.get('PATH','')])
    env['HF_XET_HIGH_PERFORMANCE']='1'
    env['HF_HOME']=str(ROOT/'.hf-cache')
    local_home=ROOT/'.runtime-data'
    local_home.mkdir(exist_ok=True)
    env['HOME']=str(local_home)
    env['USERPROFILE']=str(local_home)
    return env

def show_connection_info(process, server):
    host=server.get('host') or '127.0.0.1'
    if host in ('0.0.0.0','::','[::]'): host='127.0.0.1'
    if ':' in host and not host.startswith('['): host='['+host+']'
    base=f'http://{host}:{server.get("port",8080)}'
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    while process.poll() is None:
        try:
            with opener.open(base+'/v1/models',timeout=2) as response:
                result=json.load(response)
            rows=result.get('data',[])
            row=next((x for x in rows if x.get('status',{}).get('value') in ('loaded','ready')),None)
            if row:
                model_id=row.get('id')
                context=row.get('context_length') or row.get('meta',{}).get('n_ctx')
                if not model_id or not isinstance(context,int) or context<=0:
                    time.sleep(2); continue
                output=min(32768,max(1,context//2))
                lines=[
                    '', '='*68,
                    'АДРЕСА BASALT — откройте в браузере:',
                    f'  Веб-интерфейс, дашборд и чат:  {base}/',
                    f'  Монитор API-запросов:          {base}/api-monitor',
                    f'  Модели и их Model ID (JSON):    {base}/v1/models',
                    f'  Состояние сервера (JSON):      {base}/health',
                    '-'*68,
                    'НАСТРОЙКИ HARNESS / ZCODE:',
                    f'  Base URL:          {base}/v1',
                    '  API format:        Chat completions (/chat/completions)',
                    '  API key:           local',
                    f'  Model ID:          {model_id}',
                    f'  Context window:    {context}',
                    f'  Max output tokens: {output} (рекомендуемое значение)',
                    '  Предел ответа задаётся клиентом и ограничен свободным контекстом.',
                    '  Оставьте место для запроса, истории и рассуждений модели.',
                    '='*68, ''
                ]
                print('\n'.join(lines),flush=True)
                return
        except (OSError,ValueError,TypeError,AttributeError):
            pass
        time.sleep(2)

def serve_with_connection_info(args, env, server):
    host=server.get('host') or '127.0.0.1'
    if host in ('0.0.0.0','::','[::]'): host='127.0.0.1'
    try:
        with socket.create_connection((host.strip('[]'),int(server.get('port',8080))),timeout=1):
            raise RuntimeError('Порт Basalt уже занят. Закройте работающий сервер или измените порт в конфигурации.')
    except OSError:
        pass
    print('>', ' '.join(map(str,args)), flush=True)
    process=subprocess.Popen([str(x) for x in args],env=env,cwd=ROOT)
    monitor=threading.Thread(target=show_connection_info,args=(process,server),daemon=True)
    monitor.start()
    try:
        code=process.wait()
    except KeyboardInterrupt:
        process.wait()
        raise
    if code:
        raise subprocess.CalledProcessError(code,args)

def build_model_entry(name, data, info, model_path):
    if not data.get('models') or not isinstance(data['models'][0],dict):
        raise ValueError('В basalt_config.json отсутствует запись модели.')
    previous=data['models'][0]
    if info is not None:
        max_context=info.get('maxContext')
        requested=previous.get('max-context',65536)
        if not isinstance(requested,int) or isinstance(requested,bool) or requested<=0: requested=65536
        if isinstance(max_context,int) and not isinstance(max_context,bool) and max_context>0: requested=min(requested,max_context)
        return {'model':model_path,'gpu':previous.get('gpu','0'),'max-context':requested}
    _,_,kv,vision=MODELS[name]
    entry=dict(previous); entry.update({'model':model_path,'kv':kv})
    entry['max-context']=entry.get('max-context',65536)
    if vision: entry['vision']='dynamic'
    else: entry.pop('vision',None)
    if name != 'Qwen4-35B-A3B-NVFP4':
        for flag in ('drafter','ple-io','video-max-tokens'):
            entry.pop(flag,None)
    if name in basalt_profiles.SINGLE:
        entry.pop('max-running',None)
    return entry

def metadata_for(name):
    catalog_id=next((key for key,value in MODEL_ALIASES.items() if value==name),name)
    return catalog_model(catalog_id)

def run_model(name):
    info=None
    custom=custom_models().get(name)
    if name.startswith('Custom--'):
        if custom is None: raise ValueError('Кастомный файл модели не найден в папке models: '+name)
        info={}
    elif name not in MODELS:
        info=catalog_model(name)
        if info is None: raise ValueError('Модель отсутствует в каталоге установленной версии Basalt: '+name)
    if not PY.exists() or not (ROOT/'bin'/'basalt.exe').exists(): raise RuntimeError('Сначала запустите _Install.bat.')
    if Path(sys.executable).resolve()!=PY.resolve():
        command([PY,__file__,'run',name],env=runtime_env()); return
    if info is None:
        repo,prefix,kv,vision=MODELS[name]
    else:
        repo,prefix,kv,vision=catalog_repo(info),'',None,False
        if info.get('pack') and not repo:
            print('Адрес пакета не поддерживается автоматической загрузкой:',info['pack'],flush=True)
        print('Новая модель: используются настройки движка по умолчанию. Проверьте её руководство:',info.get('guide','docs/models/index.md'),flush=True)
    model_dir=ROOT/'models'; model_dir.mkdir(exist_ok=True)
    if custom is not None:
        choices=[(custom.name,custom.stat().st_size,True,None)]
    elif repo is None:
        local=sorted(model_dir.glob(prefix+'*.basalt'))
        if info is not None: local=sorted(model_dir.glob(name+'*.basalt'))
        if not local:
            if info is None: raise RuntimeError('Для GLM-5.3-Flash официальный готовый пакет не опубликован. Требуется конвертация: docs/models/glm-5-3-flash.md')
            raise RuntimeError('В каталоге релиза нет доступного Hugging Face пакета для '+name+'. Проверьте документацию модели; автоматическое скачивание невозможно.')
        choices=[(x.name,x.stat().st_size,True,None) for x in local]
    else:
        os.environ['HF_XET_HIGH_PERFORMANCE']='1'
        os.environ['HF_HOME']=str(ROOT/'.hf-cache')
        from huggingface_hub import HfApi, hf_hub_download
        try:
            repos=[repo]
            if name=='DeepSeek-V4.1-Flash': repos.append('florian862-art/DeepSeek-V4.1-Flash-1017-STQ-Basalt')
            if name=='Hy4-flash':
                repos.extend(['florian862-art/Hy4-flash-Hybrid-Q6_K-NVFP4-Basalt','florian862-art/Hy4-flash-Hybrid-Q5_K-Q4_K-Basalt','florian862-art/Hy4-flash-Hybrid-Q4_K-Q3_K-Basalt'])
            choices=[]
            for source in repos:
                try:
                    files=HfApi().list_repo_tree(source,recursive=True)
                    choices.extend((x.path,x.size,(model_dir/Path(x.path).name).exists(),source) for x in files if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,199}\.basalt',x.path,re.IGNORECASE) and Path(x.path).name.startswith(prefix))
                except Exception as e:
                    print('Каталог недоступен:',source,e)
        except Exception as e:
            print('Не удалось получить каталог Hugging Face:', e)
            choices=[]
        if info is not None and choices:
            matching=[item for item in choices if item[0].lower().startswith(name.lower())]
            if matching: choices=matching
            else: print('Названия файлов отличаются от ID модели. Внимательно проверьте вариант перед загрузкой.',flush=True)
        if not choices:
            choices=[(x.name,x.stat().st_size,True,None) for x in model_dir.glob((prefix or name.split('-NVFP4')[0])+'*.basalt')]
        if not choices: raise RuntimeError('Файлы модели не найдены; проверьте сеть и страницу '+repo)
    print('\nВыберите вариант модели. Размер указан для скачивания; разные варианты отличаются квантизацией и качеством:')
    for i,(file,size,exists,source) in enumerate(choices,1): print(f'{i}. {file} — {size/1e9:.1f} ГБ'+(' [уже скачан]' if exists else '')+(f' ({source})' if source else ''))
    if len(choices)==1: selected=choices[0]
    else:
        while True:
            choice=input('Номер варианта (0 — отменить): ').strip()
            if choice=='0': return
            if choice.isdigit() and 1<=int(choice)<=len(choices): selected=choices[int(choice)-1]; break
            print('Введите номер из списка.')
    filename,size,exists,source=selected
    model=model_dir/Path(filename).name
    if not exists:
        answer=input(f'Скачать {filename} ({size/1e9:.1f} ГБ) в models? [y/N]: ').strip().lower()
        if answer not in ('y','yes','д','да'): print('Загрузка отменена.'); return
        hf_hub_download(repo_id=source,filename=filename,local_dir=model_dir)
    if not model.is_file() or model.stat().st_size!=size: raise RuntimeError('Файл неполный или размер не совпадает. Повторите загрузку.')
    config=ROOT/'basalt_config.json'
    data=json.loads(config.read_text(encoding='utf-8-sig')) if config.exists() else {'version':2,'models':[{}],'server':{'host':'127.0.0.1','port':8080}}
    if not data.get('models'): raise RuntimeError('В basalt_config.json отсутствует models.')
    resolved=model.resolve(strict=True)
    if os.path.normcase(str(resolved)) != os.path.normcase(os.path.abspath(model)):
        model_path=str(resolved)
        print('Ссылка на модель:',model,'->',model_path,flush=True)
    else:
        model_path=model.relative_to(ROOT).as_posix()
    entry=build_model_entry(name,data,info,model_path)
    profiles=basalt_profiles.read_profiles(ROOT)
    if name in profiles['models']:
        metadata=info if info is not None else metadata_for(name)
        entry=basalt_profiles.apply_profile(entry,name,profiles,metadata,known=name in MODELS)
    data['models']=[entry]
    tmp=ROOT/'.basalt-model-config.json'
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Запуск', model.name, '; контекст:',entry.get('max-context','по умолчанию'),flush=True)
    serve_with_connection_info([ROOT/'bin'/'basalt.exe','serve','--config',tmp,'--python',PY],runtime_env(),data.get('server',{}))

if __name__=='__main__':
    try:
        if len(sys.argv)<2: raise ValueError('Использование: install, update или run <модель>.')
        if sys.argv[1] in ('install','update'): install(sys.argv[1]=='update')
        elif sys.argv[1]=='run': run_model(sys.argv[2])
        elif sys.argv[1]=='add-custom': add_custom_models()
        else: raise ValueError('Неизвестная команда.')
    except (Exception, KeyboardInterrupt) as e:
        print('\nОшибка:',e,flush=True)
        sys.exit(1)
