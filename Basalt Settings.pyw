import json
import math
import sys
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

import basalt_manager as manager
import basalt_profiles as profiles

ROOT=Path(__file__).resolve().parent
CONFIG=ROOT/'basalt_config.json'
BG='#181a20'

DESCRIPTIONS={
 'max-context':'Общий объём переписки, файлов и ответа, который модель учитывает за один раз. Для работы с кодом обычно нужно больше контекста; длинная переписка требует больше памяти.',
 'vram-reserve-mib':'Сколько видеопамяти оставить свободной для Windows и других программ. Большой резерв уменьшает доступную модели память; 1024 МиБ примерно равны 1 ГиБ.',
 'ram-reserve-mib':'Сколько оперативной памяти оставить системе и другим программам. Слишком маленький резерв может привести к нехватке памяти Windows.',
 'temperature':'Управляет разнообразием ответов: меньшие значения делают выбор более предсказуемым. Приложение чата может передать своё значение и заменить это.',
 'top-p':'Ограничивает набор возможных продолжений ответа: чем меньше число, тем выбор уже. Значение 1 не ограничивает выбор; клиент может передать своё значение.',
 'fit-max-tokens':'Если запрошенный ответ не помещается в оставшийся контекст, Basalt сократит его допустимую длину вместо ошибки. При этом ответ может получиться короче.',
 'kv':'Формат памяти, в которой хранится контекст переписки. Компактные форматы экономят видеопамять, но могут влиять на точность; доступные варианты зависят от модели.',
 'vision':'Позволяет модели принимать изображения: dynamic использует GPU, off отключает изображения. Включайте только для модели с поддержкой изображений; при ошибке запуска или обработки снимите флажок. Для видео также нужен FFmpeg.',
 'ple-io':'Способ чтения дополнительной таблицы модели: direct читает с диска, ram загружает таблицу в оперативную память и может ускорить работу, если памяти достаточно.',
 'drafter':'Способ ускорения генерации Qwen4. DFlash 2 и MTP дают разную скорость; результат зависит от компьютера и задачи.',
 'max-running':'Сколько запросов сервер обрабатывает одновременно. Остальные ждут очереди; каждый дополнительный запрос требует больше памяти.',
 'video-max-tokens':'Ограничивает, сколько контекста займут кадры одного видео. Больший бюджет позволяет передать больше деталей, но оставляет меньше места для текста и ответа.',
}

def recommendation(key, name, metadata):
    cap=metadata.get('maxContext')
    context=min(65536,cap) if isinstance(cap,int) and not isinstance(cap,bool) and cap>0 else 65536
    defaults={
      'max-context':f'{context} для начала; зависит от памяти',
      'vram-reserve-mib':'автоматически, зависит от видеокарты',
      'ram-reserve-mib':'2048 МиБ для начала',
      'temperature':'по умолчанию модели', 'top-p':'по умолчанию модели',
      'fit-max-tokens':'включить, чтобы избежать ошибки нехватки контекста',
      'vision':'dynamic, если нужны изображения', 'ple-io':'direct; ram при достаточном объёме ОЗУ',
      'drafter':'dflash2 для одной видеокарты', 'max-running':'1 для одного пользователя',
      'video-max-tokens':'по умолчанию модели',
    }
    if key=='vision' and name not in manager.MODELS:
        if name.lower().startswith(('custom--muse-glimmer-1.5','muse-glimmer-1.5')):
            return 'dynamic для совместимого пакета Muse Glimmer с модулем изображений'
        return 'оставить выключенным, если поддержка изображений неизвестна'
    if key=='kv':
        value=manager.MODELS[name][2] if name in manager.MODELS else None
        return f'{value} — стартовый формат сборки' if value else 'по умолчанию модели'
    if name==profiles.QWEN4 and key in ('temperature','top-p'):
        return {'temperature':'1.0 — значение модели','top-p':'0.95 — значение модели'}[key]
    return defaults.get(key,'по умолчанию модели')

def style_window(root):
    # Tk exposes a child HWND on Windows; DWM styles its top-level parent.
    if sys.platform=='win32':
        try:
            import ctypes
            root.update_idletasks()
            hwnd=ctypes.windll.user32.GetParent(root.winfo_id())
            dark=ctypes.c_int(1)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd,20,ctypes.byref(dark),ctypes.sizeof(dark)):
                ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd,19,ctypes.byref(dark),ctypes.sizeof(dark))
            caption=ctypes.c_int(0x00101010)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd,35,ctypes.byref(caption),ctypes.sizeof(caption))
            text_color=ctypes.c_int(0x00f0f0f0)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd,36,ctypes.byref(text_color),ctypes.sizeof(text_color))
        except (AttributeError,OSError):
            pass
    icon=tk.PhotoImage(width=32,height=32,master=root)
    for y in range(32):
        for x in range(32):
            dx=x-15.5; dy=y-15.5; r=math.hypot(dx,dy)
            teeth=12.1+2.7*(math.cos(8*math.atan2(dy,dx))>0.15)
            if 5.2<r<teeth: icon.put('#80a7ff',to=(x,y))
            elif r<=4.2: icon.put('#28457f',to=(x,y))
    root.iconphoto(True,icon); root._settings_icon=icon

def load_config():
    data=json.loads(CONFIG.read_text(encoding='utf-8-sig'))
    if not isinstance(data,dict) or not isinstance(data.get('models'),list) or not data['models'] or not isinstance(data['models'][0],dict):
        raise ValueError('В basalt_config.json отсутствует запись модели.')
    return data

def available_models():
    result={name:{} for name in manager.MODELS}
    for item in manager.model_catalog():
        if not isinstance(item,dict) or not manager.safe_model_id(item.get('id')): continue
        name=manager.MODEL_ALIASES.get(item['id'],item['id'])
        result[name]=item
    for name in manager.custom_models(): result[name]={}
    return result

def main():
    root=tk.Tk()
    root.title('Настройки Basalt — модели')
    root.geometry('840x760'); root.minsize(650,570); root.configure(bg=BG)
    style_window(root)
    style=ttk.Style(root); style.theme_use('clam')
    style.configure('TFrame',background=BG)
    style.configure('TCheckbutton',background=BG,foreground='#f1f3f8',font=('Segoe UI',10,'bold'))
    style.map('TCheckbutton',background=[('active',BG)],foreground=[('active','#ffffff')])
    style.configure('TEntry',padding=5)
    try:
        config=load_config()
        all_profiles=profiles.read_profiles(ROOT)
        models=available_models()
        if not models: raise ValueError('Нет доступных моделей. Сначала запустите _Install.bat.')
    except (OSError,ValueError,TypeError) as error:
        messagebox.showerror('Ошибка конфигурации',str(error),parent=root); root.destroy(); return

    frame=ttk.Frame(root,padding=18); frame.pack(fill='both',expand=True)
    tk.Label(frame,text='Настройки моделей Basalt',bg=BG,fg='white',font=('Segoe UI',17,'bold'),anchor='w').pack(fill='x')
    top=ttk.Frame(frame); top.pack(fill='x',pady=(8,4))
    tk.Label(top,text='Модель:',bg=BG,fg='white',font=('Segoe UI',10,'bold')).pack(side='left',padx=(0,12))
    selected=tk.StringVar(value=profiles.QWEN4 if profiles.QWEN4 in models else next(iter(models)))
    picker=ttk.Combobox(top,textvariable=selected,values=list(models),state='readonly',width=38); picker.pack(side='left',fill='x',expand=True)
    subtitle=tk.Label(frame,text='☒ Значение будет задано модели при сохранении.  ☐ Настройка не задаётся: используется значение Basalt по умолчанию. Подсказки — отправная точка, учитывайте память компьютера.',bg=BG,fg='#adb4c1',font=('Segoe UI',9),anchor='w',wraplength=760,justify='left')
    subtitle.pack(fill='x',pady=(2,7))
    body=ttk.Frame(frame); body.pack(fill='both',expand=True)
    canvas=tk.Canvas(body,bg=BG,highlightthickness=0,bd=0)
    scroll=ttk.Scrollbar(body,orient='vertical',command=canvas.yview)
    canvas.configure(yscrollcommand=scroll.set); scroll.pack(side='right',fill='y'); canvas.pack(side='left',fill='both',expand=True)
    content=ttk.Frame(canvas); window=canvas.create_window((0,0),window=content,anchor='nw')
    content.bind('<Configure>',lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
    canvas.bind('<Configure>',lambda e: canvas.itemconfigure(window,width=e.width))
    canvas.bind_all('<MouseWheel>',lambda e: canvas.yview_scroll(int(-e.delta/120),'units'))
    fields={}; drafts={}; active=[None]; baselines={}

    def remember():
        if active[0] is not None:
            drafts[active[0]]={key:(flag.get(),value.get()) for key,(flag,value,_) in fields.items()}

    def render(_event=None):
        remember()
        name=selected.get(); known=name in manager.MODELS
        info=None if known else models[name]
        try:
            base=manager.build_model_entry(name,config,info,'models/example.basalt')
            effective=profiles.apply_profile(base,name,all_profiles,models[name],known)
        except (ValueError,TypeError) as error:
            messagebox.showerror('Ошибка настроек',str(error),parent=root); return
        active[0]=name; baselines[name]=base
        for child in content.winfo_children(): child.destroy()
        fields.clear()
        if not known:
            tk.Label(content,text='Новая модель: доступны общие параметры; специальные параметры пока скрыты.',bg=BG,fg='#e8b86a',font=('Segoe UI',9),anchor='w',wraplength=740,justify='left').pack(fill='x',pady=(0,8))
        for key,spec in profiles.options_for(name,models[name],known).items():
            title,description,kind,default,limits=spec
            description=DESCRIPTIONS.get(key,description)
            flag_default=key in effective and (kind!='bool' or effective[key] is True)
            value_default=effective.get(key,default)
            on,old=drafts.get(name,{}).get(key,(flag_default,str(value_default)))
            flag=tk.BooleanVar(value=on); value=tk.StringVar(value=old)
            row=ttk.Frame(content); row.pack(fill='x',pady=(3,7))
            ttk.Checkbutton(row,text=f'{title}  ({key})',variable=flag).pack(anchor='w')
            tk.Label(row,text=description,bg=BG,fg='#adb4c1',font=('Segoe UI',9),anchor='w',wraplength=720,justify='left').pack(fill='x',padx=(25,0))
            if kind!='bool':
                box=ttk.Frame(row); box.pack(fill='x',padx=(25,0),pady=(3,0))
                if kind=='choice':
                    widget=ttk.Combobox(box,textvariable=value,values=limits,state='readonly',width=20)
                else:
                    widget=ttk.Entry(box,textvariable=value,width=22)
                widget.pack(side='left')
                tk.Label(box,text='  Рекомендуется: '+recommendation(key,name,models[name]),bg=BG,fg='#9cb6e6',font=('Segoe UI',9),anchor='w',wraplength=500,justify='left').pack(side='left',fill='x',expand=True)
            else:
                tk.Label(row,text='Рекомендуется: '+recommendation(key,name,models[name]),bg=BG,fg='#9cb6e6',font=('Segoe UI',9),anchor='w',wraplength=720,justify='left').pack(fill='x',padx=(25,0))
            fields[key]=(flag,value,spec)
        canvas.yview_moveto(0)

    def save():
        name=selected.get()
        try:
            selected_values={}
            unset=[]
            for key,(flag,value,spec) in fields.items():
                if flag.get(): selected_values[key]=profiles.validate(key,True if spec[2]=='bool' else value.get().strip(),spec)
                elif key in baselines[name]: unset.append(key)
            data=profiles.read_profiles(ROOT)
            previous=data['models'].get(name,{})
            if not isinstance(previous,dict) or not isinstance(previous.get('set',{}),dict) or not isinstance(previous.get('unset',[]),list):
                raise ValueError('Неверный профиль настроек модели '+name)
            visible=set(fields)
            keep_set={k:v for k,v in previous.get('set',{}).items() if k not in visible}
            keep_unset=[k for k in previous.get('unset',[]) if k not in visible]
            data['models'][name]={'set':{**keep_set,**selected_values},'unset':keep_unset+unset}
            profiles.write_profiles(ROOT,data)
        except (OSError,ValueError,TypeError) as error:
            messagebox.showerror('Не удалось сохранить',str(error),parent=root); return
        messagebox.showinfo('Готово','Настройки модели сохранены. Перезапустите Basalt, чтобы применить изменения.',parent=root)
        root.destroy()

    buttons=ttk.Frame(frame); buttons.pack(fill='x',pady=(12,0))
    tk.Button(buttons,text='Добавить',command=save,bg='#537cf0',fg='white',activebackground='#4269d8',activeforeground='white',relief='flat',font=('Segoe UI',10,'bold'),padx=24,pady=8).pack(side='right')
    tk.Button(buttons,text='Отменить',command=root.destroy,bg='#bd3d45',fg='white',activebackground='#9c3038',activeforeground='white',relief='flat',font=('Segoe UI',10,'bold'),padx=20,pady=8).pack(side='right',padx=(0,10))
    picker.bind('<<ComboboxSelected>>',render)
    render(); root.mainloop()

if __name__=='__main__': main()
