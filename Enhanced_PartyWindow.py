# Copyright 2026 © — Lovely by Drap & Nizar
# Compatible with BombSquad 1.7.61+ and 1.8+
# ba_meta require api 9
from __future__ import annotations

import colorsys
import json
import logging
import math
import os
import random
import socket
import sys
import tempfile
import textwrap
import threading
import time
import traceback
import weakref
from collections import deque
from logging.handlers import RotatingFileHandler
from typing import Any, Dict, List, Optional, Sequence, Tuple

import babase
import bascenev1 as bs
import bauiv1 as bui
import bauiv1lib.party as bui_party
from bauiv1lib.colorpicker import ColorPickerExact
from bauiv1lib.confirm import ConfirmWindow
from bauiv1lib.popup import PopupMenuWindow, PopupWindow

# Updated: 1.8 > 1.9 (Nickname controls added to player info popup)
# Updated: 1.9 > 2.0 (1.8.x compat: SpecialChar.value, get_string_width fix)
# Updated: 2.0 > 2.1 (Reply, Translate, Save features; SpecialChar 1.7.x fix)
# Updated: 2.1 > 2.2 (History arrows restored; fix chat msg duplication; translate errors; dock border)
# Updated: 2.2 > 2.3 (Fix Widget setattr crash; Google Translate; src+tgt per others/yours; Freaku-style settings)
# Updated: 2.3 > 2.4 (Trans: MyMemory+Google dual fallback, SSL proxy fix; settings UI redesign; chat border removed)
# Updated: 2.4 > 2.5 (Fix _pal AttributeError in settings; SSL unverified fallback; remove all border=2)
# Updated: 2.5 > 2.6 (Trans: 3-method fallback + HTTP MyMemory; settings UI: Freaku layout)
# Updated: 2.6 > 2.7 (Settings: pixel-perfect Freaku coords via +OX/OY shift)
# Updated: 2.7 > 2.8 (Settings: clean original UI; inbox guard in-game; update→inbox notification)
# Updated: 2.8 > 2.9 (Texture Theme: custom Texture Name input)
# Updated: 2.10.0 > 2.10.1 (Remove remaining canonical-module assumptions; install PartyWindow patch on import and app start)
# Updated: 2.10.1 > 2.10.2 (Fix surface-widget cancel/start assignments; prevent updater replacing the customized build)
# Updated: 2.9 > 2.9.2 (Texture dialog: native, palette-matched action buttons)
# Updated: 2.9.2 > 2.9.3 (Native BombSquad buttons; texture isolated from modal)
# Updated: 2.9.3 > 2.9.4 (Remove black native button faces from texture dialog)
# Updated: 2.10.2 > 2.10.3 (Responsive custom popup UI; isolate user textures; suppress 1.8.11 width warnings)
# Updated: 2.10.4 > 2.10.5 (Weak Friends callbacks; explicit close cleanup; single-panel texture; suppress decorative FX)
# Updated: 2.10.6 > 2.10.7 (Fix shared popup-heading alignment; add configurable Android keyboard Auto Send)
# Updated: 2.10.7 > 2.10.8 (Custom translation settings UI; Friends overlay cancel callback fix; lightweight popup text sizing)
# Updated: 2.10.8 > 2.10.9 (Rebuild translation settings layout; remove Friends logic-thread font measurement)
# Updated: 2.10 > 3.0 (Hub btn: angry_computer mesh+texture overlay, fallback PARTY_ICON)
# Updated: 3.0 > 3.1 (Trans settings: custom styled dropdowns replacing PopupMenu)
# Updated: 3.1 > 3.2 (Fix: remove is_top_level_window arg — not in 1.8.x)
# Updated: 3.2 > 3.3 (Trans settings: full _Overlay + _Skin with FX and rounded cards)
# Updated: 3.3 > 3.4 (Trans settings: proper bui.Window + _Skin, solid background, correct layout)
# Updated: 3.4 > 3.5 (Some adjustments)
# Updated: 3.7 > 3.8 (Menus: Invite-style flat buttons; 'Translate settings' label)
# Updated: 3.6 > 3.7 (Fix: options menu empty — no spacerwidget in bauiv1)
# Updated: 3.5 > 3.6 (i18n ar/en/es/fr + language picker, styled settings menu, gear icon button)
# Updated: 3.10 > 3.11 (Popup menus use Invite-style buttons; friends sync failure diagnostics)
# Updated: 3.9 > 3.10 (Fix: options/language menus empty — surface button is not a valid cancel_button)
# Updated: 3.8 > 3.9 (Merged Nizar's v2.10.9 build: surface buttons, texture theme, Auto Send, fixed dock)
# Updated: 3.51 > 3.52 (Add winter map and logo to main menu)
# Updated: 3.52 > 3.53 (Fix inbox chat navigation; align profile close; guard logo texture)
# Updated: 3.53 > 3.54 (Use the verified main-menu star asset across hot reloads)
# Updated: 3.54 > 3.55 (Use a scene texture handle for the main-menu logo)
# Updated: 3.55 > 3.56 (Scale seasonal logo texture to fit the BombSquad mark)
# Updated: 3.56 > 3.57 (Apply logo scale through the native animation)
# Updated: 3.57 > 3.58 (Fill the winter menu scene background)
# Updated: 3.58 > 3.59 (Use the menu-sized map for the winter scene)
# Updated: 3.59 > 3.60 (Add Lake Frigid scenery to the fitted menu scene)
# Updated: 3.60 > 3.61 (Upgrade the winter map hook during hot reload)
# Updated: 3.61 > 3.62 (Replace the wooden menu platform with a fitted ice map)
# Updated: 3.62 > 3.63 (Use the fitted menu pad with an icy surface texture)
# Updated: 3.63 > 3.64 (Make seasonal menu assets Android-safe)
# Updated: 3.64 > 3.65 (Persist Android theme and install menu hooks early)
# Updated: 3.65 > 3.66 (Enable winter main-menu scene by default)
# Updated: 3.66 > 3.67 (Use main-menu asset handles on Android)
# Updated: 3.67 > 3.68 (Use Winter labels and remove seasonal decorations)
# Updated: 3.68 > 3.69 (Add lake reflections and profile accents; make inbox immediate)
__version__ = 'v3.69'

# ── 1.8.x compat: suppress logic-thread warning in get_string_width ──────────
# In 1.8.7+ calling get_string_width() from the logic thread prints a stack
# trace for every unique string (including Arabic / emoji player names).
# The friends renderer calls it internally, so we patch babase to silence it.
try:
    _orig_get_string_width = babase.get_string_width

    def _patched_get_string_width(
            s: str,
            suppress_warning: bool = True,
            suppress_logic_thread_warning: bool = True) -> float:
        """Keep 1.8.11's language-independence warnings quiet safely."""
        try:
            return _orig_get_string_width(
                s,
                suppress_warning=suppress_warning,
                suppress_logic_thread_warning=suppress_logic_thread_warning)
        except TypeError:
            # Earlier 1.8 builds only expose suppress_logic_thread_warning.
            try:
                return _orig_get_string_width(
                    s, suppress_logic_thread_warning=suppress_logic_thread_warning)
            except TypeError:
                # 1.7.x has no suppression arguments.
                return _orig_get_string_width(s)

    babase.get_string_width = _patched_get_string_width
except Exception:
    pass


def _special_char(sc) -> str:
    """Return the string for a bui.SpecialChar, compatible with 1.7.x and 1.8.x."""
    try:
        v = sc.value
        # On 1.7.x .value is an int — use the old charstr() path
        if isinstance(v, int):
            return bui.charstr(sc)
        return v
    except Exception:
        try:
            return bui.charstr(sc)
        except Exception:
            return '?'


_LOGGER = logging.getLogger('EPW')


def _ensure_error_file_handler() -> None:
    for handler in _LOGGER.handlers:
        if getattr(handler, '_epw_error_file', False):
            # Hot reload reuses the process logger and its v3.41 error-only
            # handler; update it so v3.42+ close-button warnings are recorded.
            handler.setLevel(logging.WARNING)
            return
    try:
        log_dir = (babase.app.env.python_directory_user
                   or os.path.dirname(os.path.abspath(__file__)))
        handler = RotatingFileHandler(
            os.path.join(log_dir, 'Enhanced_PartyWindow.log'),
            maxBytes=512 * 1024, backupCount=2, encoding='utf-8')
        handler.setLevel(logging.WARNING)
        handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s %(name)s: %(message)s'))
        handler._epw_error_file = True
        _LOGGER.addHandler(handler)
        handler.stream.write(
            f'{time.strftime("%Y-%m-%d %H:%M:%S")} '
            f'EPW: {__version__} diagnostics active\n')
        handler.flush()
        try:
            sys.stdout.write(f'EPW: {__version__} diagnostics active\n')
            sys.stdout.flush()
        except Exception:
            pass
    except Exception:
        _LOGGER.warning(
            'EPW: could not enable the persistent error log',
            exc_info=True)


_ensure_error_file_handler()


def _print_exception(msg: str = '') -> None:
    try:
        _ensure_error_file_handler()
        _LOGGER.exception(msg or 'Unhandled exception')
    except Exception:
        traceback.print_exc()
    try:
        detail = traceback.format_exc()
        sys.stdout.write(f'ERROR EPW: {msg or "Unhandled exception"}\n')
        sys.stdout.write(detail)
        if not detail.endswith('\n'):
            sys.stdout.write('\n')
        sys.stdout.flush()
    except Exception:
        traceback.print_exc()


def _winter_diagnostic(message: str) -> None:
    """Write a focused Winter compatibility note to logs on every platform."""
    try:
        _ensure_error_file_handler()
        _LOGGER.warning('Winter: %s', message)
        sys.stdout.write(f'EPW Winter: {message}\n')
        sys.stdout.flush()
    except Exception:
        pass


# ── Translation (Google Translate webpage — free, no API key) ─────────────────
_TRANS_LANGS = {
    'Auto Detect': 'auto',
    'Arabic': 'ar', 'Chinese (simplified)': 'zh-CN',
    'Chinese (traditional)': 'zh-TW', 'Croatian': 'hr',
    'Czech': 'cs', 'Danish': 'da', 'Dutch': 'nl',
    'English': 'en', 'Esperanto': 'eo', 'Finnish': 'fi',
    'French': 'fr', 'German': 'de', 'Greek': 'el',
    'Hindi': 'hi', 'Hungarian': 'hu', 'Indonesian': 'id',
    'Italian': 'it', 'Japanese': 'ja', 'Korean': 'ko',
    'Malay': 'ms', 'Malayalam': 'ml', 'Marathi': 'mr',
    'Persian': 'fa', 'Polish': 'pl', 'Portuguese': 'pt',
    'Romanian': 'ro', 'Russian': 'ru', 'Serbian': 'sr',
    'Slovak': 'sk', 'Spanish': 'es', 'Swedish': 'sv',
    'Tagalog': 'tl', 'Tamil': 'ta', 'Telugu': 'te',
    'Thai': 'th', 'Turkish': 'tr', 'Ukrainian': 'uk',
    'Vietnamese': 'vi',
}
# Sorted with Auto Detect first
_TRANS_LANG_NAMES = ['Auto Detect'] + sorted(
    k for k in _TRANS_LANGS if k != 'Auto Detect')

# Config keys for source/target of others' messages and your own field
_CFG_TRANS_SRC_O = 'BetterParty_TransSrcO'   # source for others' msgs
_CFG_TRANS_TGT_O = 'BetterParty_TransTgtO'   # target for others' msgs
_CFG_TRANS_SRC_Y = 'BetterParty_TransSrcY'   # source for your field
_CFG_TRANS_TGT_Y = 'BetterParty_TransTgtY'   # target for your field


def _translate_async(text: str, target_lang: str,
                     callback: Any,
                     source_lang: str = 'auto') -> None:
    """Translate text using MyMemory, then Google Translate as a fallback.
    target_lang: lang code e.g. 'en', 'ar'. '' → 'en'.
    source_lang: lang code or 'auto'.
    callback(translated: str | None, err: str | None)
    """
    def _work() -> None:
        import urllib.request, urllib.parse, json as _json
        tgt = target_lang if target_lang else 'en'
        src = source_lang if source_lang else 'auto'
        last_err = 'net'

        def _do_callback(val, err):
            try:
                babase.pushcall(lambda: callback(val, err),
                                from_other_thread=True)
            except Exception:
                pass

        def _fetch(url, headers, timeout=10):
            """Fetch over HTTPS with the platform's normal certificate checks."""
            req = urllib.request.Request(url, headers=headers)
            return urllib.request.urlopen(req, timeout=timeout)

        # ── Method 1: MyMemory HTTPS ────────────────────────────────────────
        try:
            lang_pair = f'{src}|{tgt}' if src != 'auto' else f'en|{tgt}'
            q = urllib.parse.quote(text[:500])
            url = (f'https://api.mymemory.translated.net/get'
                   f'?q={q}&langpair={lang_pair}')
            with _fetch(url, {'User-Agent': 'Mozilla/5.0',
                              'Accept': 'application/json'}) as r:
                data = _json.loads(r.read().decode('utf-8', errors='replace'))
            status = data.get('responseStatus', 0)
            txt = (data.get('responseData') or {}).get('translatedText', '')
            if status == 200 and txt and 'INVALID' not in txt.upper():
                _do_callback(txt.strip(), None)
                return
            last_err = 'parse'
        except Exception as e1:
            last_err = 'net'

        # ── Method 2: Google Translate mobile page ──────────────────────────
        try:
            q = urllib.parse.quote(text)
            url = f'https://translate.google.com/m?tl={tgt}&sl={src}&q={q}'
            ua = ('Mozilla/5.0 (Linux; Android 10) '
                  'AppleWebKit/537.36 Chrome/91.0 Mobile Safari/537.36')
            with _fetch(url, {'User-Agent': ua}) as r:
                html = r.read().decode('utf-8', errors='replace')
            marker = '"result-container">'
            start = html.find(marker)
            if start != -1:
                start += len(marker)
                end = html.find('</div>', start)
                result = html[start:end] if end != -1 else html[start:start+500]
                for esc, ch in [('&#39;', "'"), ('&quot;', '"'),
                                 ('&amp;', '&'), ('&lt;', '<'), ('&gt;', '>')]:
                    result = result.replace(esc, ch)
                result = result.strip()
                if result:
                    _do_callback(result, None)
                    return
            last_err = 'parse'
        except Exception:
            pass

        _do_callback(None, last_err)

    threading.Thread(target=_work, daemon=True).start()


def _get_ping_color(ping_val):
    try:
        if ping_val < 75:
            return (0.0, 1.0, 0.0)
        if ping_val < 150:
            return (0.5, 1.0, 0.0)
        if ping_val < 300:
            return (1.0, 1.0, 0.0)
        if ping_val < 600:
            return (1.0, 0.5, 0.0)
        return (1.0, 0.0, 0.0)
    except Exception:
        return (0.6, 0.6, 0.6)


def _creat_Lstr_list(strings: list) -> list:
    return [babase.Lstr(value=s) for s in strings]


def _popup_scale() -> float:
    ui = bui.app.ui_v1.uiscale
    return (2.3 if ui is bui.UIScale.SMALL else
            1.65 if ui is bui.UIScale.MEDIUM else 1.23)


_FX_T0 = time.time()
_CFG_THEME = 'BetterParty_Theme'
_CFG_WINTER_MENU = 'BetterParty_WinterMenu'
_CFG_LEGACY_HOLIDAY_MENU = 'BetterParty_HolidayMenu'
_THEME_PREF_FORMAT = 'epw-theme-preference'
_THEME_PREF_VERSION = 1
_THEME_PREF_FILENAME = 'Enhanced_PartyWindow.theme.json'
_CFG_FX = 'BetterParty_FX'
_CFG_SPEED = 'BetterParty_Speed'
_CFG_HISTORY = 'BetterParty_ServerHistory'
_CFG_HUB_TAB = 'BetterParty_HubTab'
_CFG_HUB_SORT = 'BetterParty_HubSort'
_CFG_AUTO = 'BetterParty_Auto'
_CFG_MENU_SNOW = 'BetterParty_MenuSnow'
_CFG_SAVED_MSGS = 'BetterParty_SavedMsgs'      # list of saved chat messages
_CFG_MUTED_PLAYERS = 'BetterParty_MutedPlayers'
_CFG_TRANS_LANG = 'BetterParty_TransLang'      # target language for translation
_MAX_SAVED_MSGS = 50
_MAX_MUTED_PLAYERS = 200

_FX_LEVEL_NAMES = ['Off', 'Low', 'High']
_SPEED_VALUES = [0.5, 1.0, 1.8]
_SPEED_NAMES = ['Slow', 'Normal', 'Fast']

# ── Localisation (ar / en / es / fr) ─────────────────────────────────────────
_CFG_LANG = 'BetterParty_Lang'

# code, flag, native name
_LANGS: List[Tuple[str, str, str]] = [
    ('ar', '🇸🇦', 'عربية'),
    ('en', '🇬🇧', 'English'),
    ('es', '🇪🇸', 'Español'),
    ('fr', '🇫🇷', 'Français'),
]

# How each language is called in each UI language ("name with current lang").
_LANG_IN: Dict[str, Dict[str, str]] = {
    'ar': {'ar': 'العربية', 'en': 'الإنجليزية', 'es': 'الإسبانية', 'fr': 'الفرنسية'},
    'en': {'ar': 'Arabic', 'en': 'English', 'es': 'Spanish', 'fr': 'French'},
    'es': {'ar': 'Árabe', 'en': 'Inglés', 'es': 'Español', 'fr': 'Francés'},
    'fr': {'ar': 'Arabe', 'en': 'Anglais', 'es': 'Espagnol', 'fr': 'Français'},
}

_I18N: Dict[str, Dict[str, str]] = {
    # ── generic ──
    'on': {'en': 'On', 'ar': 'مفعّل', 'es': 'Activado', 'fr': 'Activé'},
    'off': {'en': 'Off', 'ar': 'متوقف', 'es': 'Desactivado', 'fr': 'Désactivé'},
    'close': {'en': 'Close', 'ar': 'إغلاق', 'es': 'Cerrar', 'fr': 'Fermer'},
    'exit': {'en': 'Exit', 'ar': 'خروج', 'es': 'Salir', 'fr': 'Quitter'},
    'save': {'en': 'Save', 'ar': 'حفظ', 'es': 'Guardar', 'fr': 'Enregistrer'},
    'copy': {'en': 'Copy', 'ar': 'نسخ', 'es': 'Copiar', 'fr': 'Copier'},
    'add': {'en': 'Add', 'ar': 'إضافة', 'es': 'Añadir', 'fr': 'Ajouter'},
    'remove': {'en': 'Remove', 'ar': 'حذف', 'es': 'Quitar', 'fr': 'Retirer'},
    'change': {'en': 'Change', 'ar': 'تغيير', 'es': 'Cambiar', 'fr': 'Modifier'},
    'join_first': {'en': 'Join a server first',
                   'ar': 'ادخل إلى سيرفر أولاً',
                   'es': 'Primero únete a un servidor',
                   'fr': "Rejoignez d'abord un serveur"},
    # ── ... menu ──
    'menu_autosend': {'en': 'Auto Send: {s}', 'ar': 'الإرسال التلقائي: {s}',
                      'es': 'Envío automático: {s}', 'fr': 'Envoi auto : {s}'},
    'st_texture': {'en': 'Texture: {n}', 'ar': 'الخلفية: {n}', 'es': 'Textura: {n}', 'fr': 'Texture : {n}'},
    'tex_applied_menu': {'en': 'Menu texture: {n}', 'ar': 'خلفية القائمة: {n}',
                         'es': 'Textura del menú: {n}', 'fr': 'Texture du menu : {n}'},
    'tex_name_item': {'en': 'Texture Name...', 'ar': 'اسم الخلفية...', 'es': 'Nombre de textura...', 'fr': 'Nom de texture...'},
    'tex_title': {'en': 'Custom Texture', 'ar': 'خلفية مخصصة', 'es': 'Textura personalizada', 'fr': 'Texture personnalisée'},
    'tex_label': {'en': 'Texture Name', 'ar': 'اسم الخلفية', 'es': 'Nombre de la textura', 'fr': 'Nom de la texture'},
    'tex_apply': {'en': 'Apply', 'ar': 'تطبيق', 'es': 'Aplicar', 'fr': 'Appliquer'},
    'tex_enter': {'en': 'Enter a Texture Name first', 'ar': 'اكتب اسم الخلفية أولاً',
                  'es': 'Primero escribe el nombre de la textura', 'fr': "Saisissez d'abord le nom de la texture"},
    'tex_notfound': {'en': 'Texture not found: {n}', 'ar': 'الخلفية غير موجودة: {n}',
                     'es': 'Textura no encontrada: {n}', 'fr': 'Texture introuvable : {n}'},
    'tex_applied': {'en': 'Texture applied: {n}', 'ar': 'تم تطبيق الخلفية: {n}',
                    'es': 'Textura aplicada: {n}', 'fr': 'Texture appliquée : {n}'},
    'hd_style': {'en': 'PARTY STYLE', 'ar': 'مظهر الشات', 'es': 'ESTILO DE LA FIESTA', 'fr': 'STYLE DE LA PARTIE'},
    'hd_theme': {'en': 'COLOR THEMES', 'ar': 'ثيمات الألوان', 'es': 'TEMAS DE COLOR', 'fr': 'THÈMES DE COULEUR'},
    'hd_texture': {'en': 'MENU TEXTURE', 'ar': 'خلفية القائمة', 'es': 'TEXTURA DEL MENÚ', 'fr': 'TEXTURE DU MENU'},
    'hd_menu': {'en': 'PARTY OPTIONS', 'ar': 'خيارات الشات', 'es': 'OPCIONES', 'fr': 'OPTIONS'},
    'hd_member': {'en': 'PLAYER ACTIONS', 'ar': 'إجراءات اللاعب', 'es': 'ACCIONES DEL JUGADOR', 'fr': 'ACTIONS JOUEUR'},
    'hd_quick': {'en': 'QUICK MESSAGES', 'ar': 'رسائل سريعة', 'es': 'MENSAJES RÁPIDOS', 'fr': 'MESSAGES RAPIDES'},
    'hd_cmds': {'en': 'CHAT COMMANDS', 'ar': 'أوامر الشات', 'es': 'COMANDOS DEL CHAT', 'fr': 'COMMANDES DU CHAT'},
    'hd_quick_rm': {'en': 'REMOVE QUICK MESSAGE', 'ar': 'حذف رسالة سريعة', 'es': 'QUITAR MENSAJE RÁPIDO', 'fr': 'SUPPRIMER UN MESSAGE RAPIDE'},
    'hd_cmds_rm': {'en': 'REMOVE CHAT COMMAND', 'ar': 'حذف أمر شات', 'es': 'QUITAR COMANDO', 'fr': 'SUPPRIMER UNE COMMANDE'},
    'hd_msg_menu': {'en': 'MESSAGE OPTIONS', 'ar': 'خيارات الرسالة', 'es': 'OPCIONES DEL MENSAJE', 'fr': 'OPTIONS DU MESSAGE'},
    'hd_chat_search': {'en': 'CHOOSE PLAYER', 'ar': 'اختر اللاعب',
                       'es': 'ELIGE JUGADOR', 'fr': 'CHOISIR UN JOUEUR'},
    'hd_trans_lang': {'en': 'TRANSLATION LANGUAGE', 'ar': 'لغة الترجمة', 'es': 'IDIOMA DE TRADUCCIÓN', 'fr': 'LANGUE DE TRADUCTION'},
    'hd_default': {'en': 'OPTIONS', 'ar': 'الخيارات', 'es': 'OPCIONES', 'fr': 'OPTIONS'},
    'menu_title': {'en': 'Options', 'ar': 'الخيارات', 'es': 'Opciones', 'fr': 'Options'},
    'menu_profile': {'en': 'Profile', 'ar': 'الملف الشخصي', 'es': 'Perfil', 'fr': 'Profil'},
    'menu_mute': {'en': 'Mute chat', 'ar': 'كتم الشات', 'es': 'Silenciar chat', 'fr': 'Couper le chat'},
    'menu_unmute': {'en': 'Unmute chat', 'ar': 'إلغاء كتم الشات', 'es': 'Activar chat', 'fr': 'Réactiver le chat'},
    'menu_clear': {'en': 'Clear chat', 'ar': 'مسح الشات', 'es': 'Borrar chat', 'fr': 'Effacer le chat'},
    'menu_reconnect': {'en': 'Auto-reconnect: {s}', 'ar': 'إعادة الاتصال تلقائياً: {s}',
                       'es': 'Reconexión automática: {s}', 'fr': 'Reconnexion auto : {s}'},
    'menu_alerts': {'en': 'Mention alerts: {s}', 'ar': 'تنبيهات الإشارة: {s}',
                    'es': 'Avisos de mención: {s}', 'fr': 'Alertes de mention : {s}'},
    'menu_greet': {'en': 'Auto-greet friends: {s}', 'ar': 'ترحيب تلقائي بالأصدقاء: {s}',
                   'es': 'Saludar amigos automáticamente: {s}', 'fr': 'Saluer les amis auto : {s}'},
    'menu_snow': {'en': 'Menu snowfall: {s}', 'ar': 'تساقط الثلج في القائمة: {s}',
                  'es': 'Nieve en el menú: {s}', 'fr': 'Neige au menu : {s}'},
    'menu_copyip': {'en': 'Copy IP:Port', 'ar': 'نسخ IP:Port', 'es': 'Copiar IP:Puerto', 'fr': "Copier IP:Port"},
    'menu_trans': {'en': 'Translate settings', 'ar': 'إعدادات الترجمة',
                   'es': 'Ajustes de traducción', 'fr': 'Réglages de traduction'},
    'menu_lang': {'en': '🌍 Language', 'ar': '🌍 اللغة', 'es': '🌍 Idioma', 'fr': '🌍 Langue'},
    'menu_credits': {'en': 'Credits', 'ar': 'عن المود', 'es': 'Créditos', 'fr': 'Crédits'},
    'menu_backup': {'en': 'Settings backup', 'ar': 'نسخ الإعدادات احتياطياً',
                    'es': 'Copia de ajustes', 'fr': 'Sauvegarde des réglages'},
    'menu_chat_search': {'en': 'Search chat', 'ar': 'البحث في الشات',
                         'es': 'Buscar en el chat', 'fr': 'Rechercher dans le chat'},
    'menu_muted_players': {'en': 'Muted players', 'ar': 'اللاعبون المكتومون',
                           'es': 'Jugadores silenciados', 'fr': 'Joueurs ignorés'},
    'chat_search_title': {'en': 'Chat Search', 'ar': 'البحث في الشات',
                          'es': 'Buscar en el chat', 'fr': 'Recherche dans le chat'},
    'chat_search_hint': {
        'en': 'Search recent game-held chat and saved messages. EPW does not store a new transcript.',
        'ar': 'ابحث في سجل الشات الحالي والرسائل المحفوظة. لا ينشئ EPW سجلاً جديداً.',
        'es': 'Busca en el chat reciente del juego y mensajes guardados. EPW no crea un historial nuevo.',
        'fr': "Recherche dans le chat récent du jeu et les messages enregistrés. EPW ne crée pas de nouvel historique."},
    'chat_search_text': {'en': 'Message text', 'ar': 'نص الرسالة',
                         'es': 'Texto del mensaje', 'fr': 'Texte du message'},
    'chat_search_player': {'en': 'Player filter', 'ar': 'تصفية اللاعب',
                           'es': 'Filtrar jugador', 'fr': 'Filtre joueur'},
    'chat_search_all_players': {'en': 'All players', 'ar': 'كل اللاعبين',
                                'es': 'Todos los jugadores', 'fr': 'Tous les joueurs'},
    'chat_search_recent': {'en': 'RECENT', 'ar': 'حديث', 'es': 'RECIENTE',
                           'fr': 'RÉCENT'},
    'chat_search_saved': {'en': 'SAVED', 'ar': 'محفوظ', 'es': 'GUARDADO',
                          'fr': 'ENREGISTRÉ'},
    'chat_search_results': {'en': '{n} results (max 100 shown)',
                            'ar': '{n} نتيجة (يعرض 100 كحد أقصى)',
                            'es': '{n} resultados (máx. 100)',
                            'fr': '{n} résultats (100 max.)'},
    'chat_search_none': {'en': 'No matching messages',
                         'ar': 'لا توجد رسائل مطابقة',
                         'es': 'No hay mensajes coincidentes',
                         'fr': 'Aucun message correspondant'},
    'chat_search_failed': {'en': 'Could not read chat messages',
                           'ar': 'تعذّرت قراءة رسائل الشات',
                           'es': 'No se pudieron leer los mensajes',
                           'fr': 'Impossible de lire les messages du chat'},
    'chat_search_go': {'en': 'Search', 'ar': 'بحث', 'es': 'Buscar',
                       'fr': 'Rechercher'},
    'chat_search_clear': {'en': 'Clear', 'ar': 'مسح', 'es': 'Limpiar',
                          'fr': 'Effacer'},
    'chat_search_mutes': {'en': 'Manage mutes', 'ar': 'إدارة الكتم',
                          'es': 'Gestionar silencios', 'fr': 'Gérer les joueurs ignorés'},
    'muted_title': {'en': 'Muted Players', 'ar': 'اللاعبون المكتومون',
                    'es': 'Jugadores silenciados', 'fr': 'Joueurs ignorés'},
    'muted_none': {'en': 'No players are muted locally.',
                   'ar': 'لا يوجد لاعبون مكتومون محلياً.',
                   'es': 'No hay jugadores silenciados localmente.',
                   'fr': 'Aucun joueur n’est ignoré localement.'},
    'muted_unmute': {'en': 'Unmute {n}', 'ar': 'إلغاء كتم {n}',
                     'es': 'Activar a {n}', 'fr': 'Réactiver {n}'},
    'muted_added': {'en': 'Locally muted {n}.',
                    'ar': 'تم كتم {n} محلياً.',
                    'es': '{n} silenciado localmente.',
                    'fr': '{n} ignoré localement.'},
    'muted_removed': {'en': 'Locally unmuted {n}.',
                      'ar': 'تم إلغاء كتم {n} محلياً.',
                      'es': '{n} reactivado localmente.',
                      'fr': '{n} réactivé localement.'},
    'muted_failed': {'en': 'Could not update the local mute list.',
                     'ar': 'تعذّر تحديث قائمة الكتم المحلي.',
                     'es': 'No se pudo actualizar la lista de silencios.',
                     'fr': 'Impossible de mettre à jour la liste des joueurs ignorés.'},
    'muted_no_account': {
        'en': 'This player has no account ID; local mute is unavailable.',
        'ar': 'لا يملك هذا اللاعب معرّف حساب؛ الكتم المحلي غير متاح.',
        'es': 'Este jugador no tiene ID de cuenta; no se puede silenciar localmente.',
        'fr': "Ce joueur n’a pas d’identifiant de compte ; l’ignorance locale est indisponible."},
    'mb_mute_local': {'en': 'Mute locally', 'ar': 'كتم محلي',
                      'es': 'Silenciar localmente', 'fr': 'Ignorer localement'},
    'mb_unmute_local': {'en': 'Unmute locally', 'ar': 'إلغاء الكتم المحلي',
                        'es': 'Reactivar localmente', 'fr': 'Réactiver localement'},
    'backup_title': {'en': 'Settings Backup', 'ar': 'نسخة احتياطية للإعدادات',
                     'es': 'Copia de seguridad', 'fr': 'Sauvegarde des réglages'},
    'backup_warning': {
        'en': 'Includes saved messages, favorite servers, and muted player IDs. Keep it private; friend login credentials are excluded.',
        'ar': 'تتضمن الرسائل المحفوظة والسيرفرات المفضلة ومعرّفات اللاعبين المكتومين. احتفظ بها خاصة؛ بيانات دخول الأصدقاء غير مضمنة.',
        'es': 'Incluye mensajes guardados, servidores favoritos e IDs silenciados. Guárdala en privado; no incluye credenciales de amigos.',
        'fr': 'Inclut les messages enregistrés, les serveurs favoris et les identifiants ignorés. Gardez-la privée ; les identifiants amis sont exclus.'},
    'backup_input': {'en': 'Paste backup text here', 'ar': 'ألصق نص النسخة هنا',
                     'es': 'Pega aquí la copia', 'fr': 'Collez la sauvegarde ici'},
    'backup_copy': {'en': 'Copy backup', 'ar': 'نسخ النسخة',
                    'es': 'Copiar', 'fr': 'Copier'},
    'backup_restore': {'en': 'Restore', 'ar': 'استعادة',
                       'es': 'Restaurar', 'fr': 'Restaurer'},
    'backup_copied': {'en': 'Backup copied. Keep it private.',
                      'ar': 'تم نسخ النسخة. احتفظ بها خاصة.',
                      'es': 'Copia realizada. Guárdala en privado.',
                      'fr': 'Sauvegarde copiée. Gardez-la privée.'},
    'backup_export_failed': {'en': 'Could not create settings backup.',
                             'ar': 'تعذّر إنشاء نسخة احتياطية للإعدادات.',
                             'es': 'No se pudo crear la copia de seguridad.',
                             'fr': 'Impossible de créer la sauvegarde.'},
    'backup_manual': {'en': 'Clipboard unavailable; copy the text manually.',
                      'ar': 'الحافظة غير متاحة؛ انسخ النص يدوياً.',
                      'es': 'Portapapeles no disponible; copia el texto manualmente.',
                      'fr': 'Presse-papiers indisponible ; copiez le texte manuellement.'},
    'backup_invalid': {'en': 'Invalid or unsupported backup.',
                       'ar': 'نسخة احتياطية غير صالحة أو غير مدعومة.',
                       'es': 'Copia no válida o no compatible.',
                       'fr': 'Sauvegarde invalide ou non prise en charge.'},
    'backup_confirm': {
        'en': 'Restore these EPW settings and saved messages? Current EPW favorites will be replaced.',
        'ar': 'هل تريد استعادة إعدادات ورسائل EPW؟ ستُستبدل المفضلة الحالية.',
        'es': '¿Restaurar ajustes y mensajes de EPW? Se reemplazarán los favoritos actuales.',
        'fr': 'Restaurer ces réglages et messages EPW ? Les favoris EPW actuels seront remplacés.'},
    'backup_restored': {
        'en': 'Settings restored. Reopen the party window to apply them.',
        'ar': 'تمت الاستعادة. أعد فتح نافذة المجموعة لتطبيقها.',
        'es': 'Ajustes restaurados. Reabre la ventana de grupo para aplicarlos.',
        'fr': 'Réglages restaurés. Rouvrez la fenêtre de groupe pour les appliquer.'},
    'backup_failed': {'en': 'Could not restore settings.',
                      'ar': 'تعذّرت استعادة الإعدادات.',
                      'es': 'No se pudieron restaurar los ajustes.',
                      'fr': 'Impossible de restaurer les réglages.'},
    'lang_title': {'en': 'Language', 'ar': 'اللغة', 'es': 'Idioma', 'fr': 'Langue'},
    'lang_set': {'en': 'Language: {n}', 'ar': 'اللغة: {n}', 'es': 'Idioma: {n}', 'fr': 'Langue : {n}'},
    # ── live status / reconnect ──
    'disc_reconnect': {
        'en': 'Disconnected. Auto-reconnect in 5 s (turn it off in the ... menu)',
        'ar': 'انقطع الاتصال. سنعيد المحاولة بعد 5 ثوانٍ (يمكنك إيقاف ذلك من قائمة ...)',
        'es': 'Desconectado. Reconectando en 5 s (puedes desactivarlo en el menú ...)',
        'fr': 'Déconnecté. Reconnexion dans 5 s (désactivable dans le menu ...)'},
    'reconnect_gave_up': {'en': 'Auto-reconnect gave up',
                          'ar': 'تعذّرت إعادة الاتصال، تم التوقف',
                          'es': 'Se canceló la reconexión automática',
                          'fr': 'Reconnexion automatique abandonnée'},
    'reconnecting': {'en': 'Reconnecting ({n}/3) ...', 'ar': 'جارٍ إعادة الاتصال ({n}/3) ...',
                     'es': 'Reconectando ({n}/3) ...', 'fr': 'Reconnexion ({n}/3) ...'},
    'opening_discord': {'en': 'Opening Discord ...', 'ar': 'جارٍ فتح ديسكورد ...',
                        'es': 'Abriendo Discord ...', 'fr': 'Ouverture de Discord ...'},
    'discord_copied': {'en': 'Discord link copied', 'ar': 'تم نسخ رابط ديسكورد',
                       'es': 'Enlace de Discord copiado', 'fr': 'Lien Discord copié'},
    'sub_online': {'en': 'online {t}   |   {n} players', 'ar': 'متصل {t}   |   {n} لاعبين',
                   'es': 'en línea {t}   |   {n} jugadores', 'fr': 'en ligne {t}   |   {n} joueurs'},
    'sub_connecting': {'en': 'connecting...', 'ar': 'جارٍ الاتصال...',
                       'es': 'conectando...', 'fr': 'connexion...'},
    'sub_hosting': {'en': 'hosting   |   {n} players', 'ar': 'استضافة   |   {n} لاعبين',
                    'es': 'anfitrión   |   {n} jugadores', 'fr': 'hôte   |   {n} joueurs'},
    'sub_offline': {'en': 'not connected', 'ar': 'غير متصل', 'es': 'sin conexión', 'fr': 'non connecté'},
    # ── credits / edit server ──
    'credits_title': {'en': 'Credits', 'ar': 'عن المود', 'es': 'Créditos', 'fr': 'Crédits'},
    'edit_server': {'en': 'Edit server', 'ar': 'تعديل السيرفر', 'es': 'Editar servidor', 'fr': 'Modifier le serveur'},
    'f_name': {'en': 'Name', 'ar': 'الاسم', 'es': 'Nombre', 'fr': 'Nom'},
    'f_address': {'en': 'Address', 'ar': 'العنوان', 'es': 'Dirección', 'fr': 'Adresse'},
    'f_port': {'en': 'Port', 'ar': 'المنفذ', 'es': 'Puerto', 'fr': 'Port'},
    'bad_addr': {'en': 'Invalid address or port', 'ar': 'عنوان أو منفذ غير صالح',
                 'es': 'Dirección o puerto no válido', 'fr': 'Adresse ou port invalide'},
    # ── server hub ──
    'hub_title': {'en': 'Servers', 'ar': 'السيرفرات', 'es': 'Servidores', 'fr': 'Serveurs'},
    'hub_history': {'en': 'History', 'ar': 'السجل', 'es': 'Historial', 'fr': 'Historique'},
    'hub_favs': {'en': 'Favorites', 'ar': 'المفضلة', 'es': 'Favoritos', 'fr': 'Favoris'},
    'hub_search': {'en': 'search...', 'ar': 'بحث...', 'es': 'buscar...', 'fr': 'rechercher...'},
    'hub_search_desc': {'en': 'Search', 'ar': 'بحث', 'es': 'Buscar', 'fr': 'Recherche'},
    'hub_join': {'en': 'JOIN', 'ar': 'دخول', 'es': 'UNIRSE', 'fr': 'REJOINDRE'},
    'hub_fav': {'en': 'Favorite', 'ar': 'تفضيل', 'es': 'Favorito', 'fr': 'Favori'},
    'hub_unfav': {'en': 'Unfavorite', 'ar': 'إزالة من المفضلة', 'es': 'Quitar favorito', 'fr': 'Retirer des favoris'},
    'hub_edit': {'en': 'Edit name/ip/port', 'ar': 'تعديل الاسم / IP / المنفذ',
                 'es': 'Editar nombre/ip/puerto', 'fr': 'Modifier nom/ip/port'},
    'hub_ping_all': {'en': 'Ping all', 'ar': 'فحص الكل', 'es': 'Ping a todos', 'fr': 'Ping de tous'},
    'hub_delete': {'en': 'Delete', 'ar': 'حذف', 'es': 'Eliminar', 'fr': 'Supprimer'},
    'hub_sort': {'en': 'Sort: {s}', 'ar': 'الترتيب: {s}', 'es': 'Orden: {s}', 'fr': 'Tri : {s}'},
    'sort_recent': {'en': 'Recent', 'ar': 'الأحدث', 'es': 'Recientes', 'fr': 'Récents'},
    'sort_name': {'en': 'A-Z', 'ar': 'أبجدي', 'es': 'A-Z', 'fr': 'A-Z'},
    'sort_joins': {'en': 'Most joined', 'ar': 'الأكثر دخولاً', 'es': 'Más visitados', 'fr': 'Les plus rejoints'},
    'sort_ping': {'en': 'Ping', 'ar': 'البنج', 'es': 'Ping', 'fr': 'Ping'},
    'select_server': {'en': 'Select a server first', 'ar': 'اختر سيرفراً أولاً',
                      'es': 'Primero elige un servidor', 'fr': "Choisissez d'abord un serveur"},
    'joining': {'en': 'Joining {n} ...', 'ar': 'جارٍ الدخول إلى {n} ...',
                'es': 'Uniéndose a {n} ...', 'fr': 'Connexion à {n} ...'},
    'fav_removed': {'en': 'Removed from favorites: {n}', 'ar': 'أُزيل من المفضلة: {n}',
                    'es': 'Quitado de favoritos: {n}', 'fr': 'Retiré des favoris : {n}'},
    'fav_saved': {'en': 'Saved to favorites: {n}', 'ar': 'أُضيف إلى المفضلة: {n}',
                  'es': 'Guardado en favoritos: {n}', 'fr': 'Ajouté aux favoris : {n}'},
    'fav_added2': {'en': 'Saved: {n}  ({a})', 'ar': 'تم الحفظ: {n}  ({a})',
                   'es': 'Guardado: {n}  ({a})', 'fr': 'Enregistré : {n}  ({a})'},
    'fav_renamed': {'en': 'Renamed favorite: {o} -> {n}', 'ar': 'تمت إعادة تسمية المفضلة: {o} ← {n}',
                    'es': 'Favorito renombrado: {o} -> {n}', 'fr': 'Favori renommé : {o} -> {n}'},
    'fav_exists': {'en': 'Already in favorites: {n}', 'ar': 'موجود بالفعل في المفضلة: {n}',
                   'es': 'Ya está en favoritos: {n}', 'fr': 'Déjà dans les favoris : {n}'},
    # ── player card ──
    'pc_account': {'en': 'ACCOUNT NAME', 'ar': 'اسم الحساب', 'es': 'NOMBRE DE CUENTA', 'fr': 'NOM DU COMPTE'},
    'pc_profile': {'en': 'PROFILE NAME', 'ar': 'اسم البروفايل', 'es': 'NOMBRE DE PERFIL', 'fr': 'NOM DU PROFIL'},
    'pc_client': {'en': 'CLIENT ID', 'ar': 'معرّف العميل', 'es': 'ID DE CLIENTE', 'fr': 'ID CLIENT'},
    'pc_nick': {'en': 'NICKNAME', 'ar': 'اللقب', 'es': 'APODO', 'fr': 'SURNOM'},
    'pc_notset': {'en': 'Not set', 'ar': 'غير محدد', 'es': 'Sin definir', 'fr': 'Non défini'},
    'pc_player': {'en': 'Player', 'ar': 'لاعب', 'es': 'Jugador', 'fr': 'Joueur'},
    'pc_hint': {'en': 'tap Add to put a name in your message box',
                'ar': 'اضغط «إضافة» لوضع الاسم في خانة رسالتك',
                'es': 'pulsa Añadir para poner el nombre en tu mensaje',
                'fr': 'appuyez sur Ajouter pour mettre le nom dans votre message'},
    'pc_host': {'en': 'host', 'ar': 'المضيف', 'es': 'anfitrión', 'fr': 'hôte'},
    'pc_client_n': {'en': 'client {c}', 'ar': 'عميل {c}', 'es': 'cliente {c}', 'fr': 'client {c}'},
    'pc_addnick': {'en': 'Add Nick', 'ar': 'إضافة لقب', 'es': 'Añadir apodo', 'fr': 'Ajouter surnom'},
    'pc_kick': {'en': 'Kick / admin ...', 'ar': 'طرد / إدارة ...', 'es': 'Expulsar / admin ...', 'fr': 'Exclure / admin ...'},
    'pc_noid': {'en': 'Could not identify player', 'ar': 'تعذّر التعرّف على اللاعب',
                'es': 'No se pudo identificar al jugador', 'fr': "Impossible d'identifier le joueur"},
    'pc_nickset': {'en': 'Nickname set: #{n}', 'ar': 'تم تعيين اللقب: #{n}',
                   'es': 'Apodo asignado: #{n}', 'fr': 'Surnom défini : #{n}'},
    'pc_nickrm': {'en': 'Nickname removed', 'ar': 'تم حذف اللقب', 'es': 'Apodo eliminado', 'fr': 'Surnom supprimé'},
    'pc_added': {'en': 'Added to message: {v}', 'ar': 'أُضيف إلى الرسالة: {v}',
                 'es': 'Añadido al mensaje: {v}', 'fr': 'Ajouté au message : {v}'},
    # ── translation settings ──
    'ts_title': {'en': 'Translation Settings', 'ar': 'إعدادات الترجمة',
                 'es': 'Ajustes de traducción', 'fr': 'Réglages de traduction'},
    'ts_from': {'en': 'FROM', 'ar': 'من', 'es': 'DE', 'fr': 'DE'},
    'ts_to': {'en': 'TO', 'ar': 'إلى', 'es': 'A', 'fr': 'VERS'},
    'ts_hint': {'en': 'Single tap = translate  •  Double tap = settings',
                'ar': 'ضغطة واحدة = ترجمة  •  ضغطتان = الإعدادات',
                'es': 'Un toque = traducir  •  Doble toque = ajustes',
                'fr': 'Un appui = traduire  •  Double appui = réglages'},
    'ts_others': {'en': 'Others', 'ar': 'الآخرون', 'es': 'Otros', 'fr': 'Autres'},
    'ts_you': {'en': 'You', 'ar': 'أنت', 'es': 'Tú', 'fr': 'Vous'},
    'tr_net': {'en': 'Translate: network error', 'ar': 'الترجمة: خطأ في الاتصال',
               'es': 'Traducción: error de red', 'fr': 'Traduction : erreur réseau'},
    'tr_parse': {'en': 'Translate: failed to parse response', 'ar': 'الترجمة: تعذّرت قراءة الرد',
                 'es': 'Traducción: respuesta no válida', 'fr': 'Traduction : réponse illisible'},
    'tr_working': {'en': 'Translating…', 'ar': 'جارٍ الترجمة…', 'es': 'Traduciendo…', 'fr': 'Traduction…'},
    'tr_nothing': {'en': 'Nothing to translate', 'ar': 'لا يوجد ما يُترجم',
                   'es': 'No hay nada que traducir', 'fr': 'Rien à traduire'},
    # ── main window ──
    'style': {'en': 'Style', 'ar': 'المظهر', 'es': 'Estilo', 'fr': 'Style'},
    'quick': {'en': 'Quick', 'ar': 'سريع', 'es': 'Rápido', 'fr': 'Rapide'},
    'nobody': {'en': 'nobody here yet', 'ar': 'لا أحد هنا بعد', 'es': 'aún no hay nadie', 'fr': "personne pour l'instant"},
    'saved_title': {'en': 'Saved Messages', 'ar': 'الرسائل المحفوظة', 'es': 'Mensajes guardados', 'fr': 'Messages enregistrés'},
    'saved_none': {'en': 'No saved messages yet', 'ar': 'لا توجد رسائل محفوظة بعد',
                   'es': 'Aún no hay mensajes guardados', 'fr': 'Aucun message enregistré'},
    'msg_saved': {'en': 'Message saved ☆', 'ar': 'تم حفظ الرسالة ☆', 'es': 'Mensaje guardado ☆', 'fr': 'Message enregistré ☆'},
    'chat_empty': {'en': 'Empty chat', 'ar': 'الشات فارغ', 'es': 'El chat está vacío', 'fr': 'Le chat est vide'},
    'no_ping': {'en': 'No ping yet', 'ar': 'لا يوجد بنج بعد', 'es': 'Aún no hay ping', 'fr': 'Pas encore de ping'},
    'type_first': {'en': 'Type something in the box first', 'ar': 'اكتب شيئاً في الخانة أولاً',
                   'es': 'Escribe algo en el cuadro primero', 'fr': "Écrivez d'abord quelque chose"},
    'list_added': {'en': 'Added: {t}', 'ar': 'تمت الإضافة: {t}', 'es': 'Añadido: {t}', 'fr': 'Ajouté : {t}'},
    'list_removed': {'en': 'Removed: {t}', 'ar': 'تم الحذف: {t}', 'es': 'Eliminado: {t}', 'fr': 'Supprimé : {t}'},
    # ── message / member menus ──
    'mm_reply': {'en': '↩ Reply', 'ar': '↩ رد', 'es': '↩ Responder', 'fr': '↩ Répondre'},
    'mm_translate': {'en': 'Translate', 'ar': 'ترجمة', 'es': 'Traducir', 'fr': 'Traduire'},
    'mm_save': {'en': '☆ Save', 'ar': '☆ حفظ', 'es': '☆ Guardar', 'fr': '☆ Enregistrer'},
    'mm_copy': {'en': 'Copy', 'ar': 'نسخ', 'es': 'Copiar', 'fr': 'Copier'},
    'mb_kick': {'en': 'Kick', 'ar': 'طرد', 'es': 'Expulsar', 'fr': 'Exclure'},
    'mb_kickvote': {'en': 'Kick vote', 'ar': 'تصويت طرد', 'es': 'Votar expulsión', 'fr': "Vote d'exclusion"},
    'mb_chatcmd': {'en': 'Chat: /{c}', 'ar': 'أمر الشات: /{c}', 'es': 'Chat: /{c}', 'fr': 'Chat : /{c}'},
    'mb_copyname': {'en': 'Copy name', 'ar': 'نسخ الاسم', 'es': 'Copiar nombre', 'fr': 'Copier le nom'},
    'mb_nick': {'en': 'Nick: #{n}', 'ar': 'اللقب: #{n}', 'es': 'Apodo: #{n}', 'fr': 'Surnom : #{n}'},
    # ── style menu ──
    'st_themes': {'en': 'Themes  ({n})', 'ar': 'الثيمات  ({n})', 'es': 'Temas  ({n})', 'fr': 'Thèmes  ({n})'},
    'st_custom': {'en': 'Custom colors', 'ar': 'ألوان مخصصة', 'es': 'Colores personalizados', 'fr': 'Couleurs personnalisées'},
    'st_random': {'en': 'Random theme', 'ar': 'ثيم عشوائي', 'es': 'Tema aleatorio', 'fr': 'Thème aléatoire'},
    'st_auto': {'en': 'Auto theme: {s}', 'ar': 'ثيم تلقائي: {s}', 'es': 'Tema automático: {s}', 'fr': 'Thème auto : {s}'},
    'st_winter_menu': {'en': 'Winter main menu: {s}', 'ar': 'القائمة الشتوية: {s}', 'es': 'Menú de invierno: {s}', 'fr': 'Menu principal hivernal : {s}'},
    'st_winter_menu_restart': {'en': 'Restart BombSquad to refresh the winter scene.', 'ar': 'أعد تشغيل BombSquad لتحديث المشهد الشتوي.', 'es': 'Reinicia BombSquad para actualizar la escena invernal.', 'fr': 'Redémarrez BombSquad pour actualiser la scène du menu.'},
    'st_fx': {'en': 'Effects: {s}', 'ar': 'المؤثرات: {s}', 'es': 'Efectos: {s}', 'fr': 'Effets : {s}'},
    'st_speed': {'en': 'Speed: {s}', 'ar': 'السرعة: {s}', 'es': 'Velocidad: {s}', 'fr': 'Vitesse : {s}'},
    'st_anim': {'en': 'Animation speed: {s}', 'ar': 'سرعة الحركة: {s}', 'es': 'Velocidad de animación: {s}', 'fr': "Vitesse d'animation : {s}"},
    'st_theme_msg': {'en': 'Theme: {n}', 'ar': 'الثيم: {n}', 'es': 'Tema: {n}', 'fr': 'Thème : {n}'},
    'fx_0': {'en': 'Off', 'ar': 'متوقفة', 'es': 'Desactivados', 'fr': 'Désactivés'},
    'fx_1': {'en': 'Low', 'ar': 'خفيفة', 'es': 'Bajos', 'fr': 'Réduits'},
    'fx_2': {'en': 'High', 'ar': 'عالية', 'es': 'Altos', 'fr': 'Élevés'},
    'sp_0': {'en': 'Slow', 'ar': 'بطيئة', 'es': 'Lenta', 'fr': 'Lente'},
    'sp_1': {'en': 'Normal', 'ar': 'عادية', 'es': 'Normal', 'fr': 'Normale'},
    'sp_2': {'en': 'Fast', 'ar': 'سريعة', 'es': 'Rápida', 'fr': 'Rapide'},
    # ── updater ──
    'up_title': {'en': 'EPW Update Available', 'ar': 'تحديث جديد متاح لـ EPW',
                 'es': 'Actualización de EPW disponible', 'fr': 'Mise à jour EPW disponible'},
    'up_new': {'en': 'New version {v}, released — download it now',
               'ar': 'صدر الإصدار {v} — حمّله الآن',
               'es': 'Nueva versión {v} disponible: descárgala ahora',
               'fr': 'Nouvelle version {v} disponible — téléchargez-la maintenant'},
    'up_ready': {'en': 'The update is ready. Tap download to apply it now.',
                 'ar': 'التحديث جاهز. اضغط «تحميل» لتطبيقه الآن.',
                 'es': 'La actualización está lista. Pulsa descargar para aplicarla.',
                 'fr': 'La mise à jour est prête. Appuyez sur télécharger pour l\'appliquer.'},
    'up_btn': {'en': '⬇  Download & Apply', 'ar': '⬇  تحميل وتطبيق',
               'es': '⬇  Descargar y aplicar', 'fr': '⬇  Télécharger et appliquer'},
    'up_inbox': {'en': 'Or open inbox to see all messages', 'ar': 'أو افتح الوارد لعرض كل الرسائل',
                 'es': 'O abre la bandeja para ver todos los mensajes',
                 'fr': 'Ou ouvrez la boîte de réception pour tout voir'},
    'up_applying': {'en': 'Applying update…', 'ar': 'جارٍ تطبيق التحديث…',
                    'es': 'Aplicando actualización…', 'fr': 'Application de la mise à jour…'},
    'up_failed': {'en': 'Update failed — please restart', 'ar': 'فشل التحديث — أعد تشغيل اللعبة',
                  'es': 'Falló la actualización: reinicia el juego', 'fr': 'Échec de la mise à jour — redémarrez le jeu'},
    'up_newmsg': {'en': 'New message, check inbox.', 'ar': 'رسالة جديدة، تفقّد الوارد.',
                  'es': 'Mensaje nuevo, revisa la bandeja.', 'fr': 'Nouveau message, consultez la boîte.'},
    'up_avail': {'en': 'EPW {v} available — check inbox!', 'ar': 'EPW {v} متاح — تفقّد الوارد!',
                 'es': 'EPW {v} disponible: ¡revisa la bandeja!', 'fr': 'EPW {v} disponible — consultez la boîte !'},
}


def _cur_lang() -> str:
    try:
        lg = babase.app.config.get(_CFG_LANG, 'en')
    except Exception:
        lg = 'en'
    return lg if lg in _LANG_IN else 'en'


def _T(key: str, **kw: Any) -> str:
    """Translate UI string `key` into the current language."""
    row = _I18N.get(key)
    if row is None:
        return key
    s = row.get(_cur_lang()) or row.get('en') or key
    if kw:
        try:
            s = s.format(**kw)
        except Exception:
            pass
    return s


def _lang_menu_label(code: str, flag: str, native: str) -> str:
    """'🇸🇦 | عربية · <name in current language>' (suffix skipped if same)."""
    cur = _LANG_IN[_cur_lang()][code]
    return f'{flag} | {native}' + ('' if cur == native else f' · {cur}')


THEMES: Dict[str, Dict[str, Any]] = {
    'Aurora': dict(a=(0.16, 0.38, 0.92), b=(0.16, 0.75, 0.35), mode='wave',
                   tex=('circleSoft', 'star'), dir=1),
    'Neon Pink': dict(a=(1.0, 0.12, 0.62), b=(0.55, 0.15, 1.0), mode='wave',
                      tex=('heart', 'star', 'circleSoft'), dir=1),
    'Lava': dict(a=(1.0, 0.28, 0.05), b=(0.75, 0.05, 0.12), mode='wave',
                 tex=('star', 'circleSoft'), dir=1),
    'Ocean': dict(a=(0.05, 0.40, 0.95), b=(0.02, 0.78, 0.80), mode='wave',
                  tex=('circleOutline', 'circleSoft'), dir=1),
    'Toxic': dict(a=(0.25, 0.95, 0.12), b=(0.75, 0.90, 0.10), mode='wave',
                  tex=('circleSoft', 'star'), dir=1),
    'Galaxy': dict(a=(0.40, 0.10, 0.85), b=(0.08, 0.15, 0.55), mode='wave',
                   tex=('star', 'star', 'circleSoft'), dir=1),
    'Candy': dict(a=(1.0, 0.55, 0.80), b=(0.50, 0.80, 1.0), mode='wave',
                  tex=('heart', 'circleSoft'), dir=1),
    'Gold Rush': dict(a=(1.0, 0.78, 0.12), b=(0.95, 0.45, 0.05), mode='wave',
                      tex=('star', 'circleSoft'), dir=1),
    'Frost': dict(a=(0.55, 0.85, 1.0), b=(0.85, 0.93, 1.0), mode='wave',
                  tex=('circleSoft', 'star'), dir=-1),
    'Winter': dict(a=(0.20, 0.56, 0.96), b=(0.22, 0.82, 0.98), mode='wave',
                   tex=('circleSoft', 'circleOutline'), dir=-1),
    'Sunset': dict(a=(1.0, 0.35, 0.25), b=(0.65, 0.20, 0.90), mode='wave',
                   tex=('circleSoft', 'star'), dir=1),
    'Matrix': dict(a=(0.05, 0.80, 0.25), b=(0.0, 0.45, 0.15), mode='wave',
                   tex=('circleSoft',), dir=-1),
    'Midnight': dict(a=(0.08, 0.10, 0.30), b=(0.22, 0.12, 0.48), mode='wave',
                     tex=('star', 'circleSoft'), dir=1),
    'Rainbow': dict(a=(1.0, 0.2, 0.2), b=(0.2, 0.2, 1.0), mode='rainbow',
                    tex=('star', 'heart', 'circleSoft'), dir=1),
}
THEME_ORDER = list(THEMES.keys())


def _theme_preference_path() -> str:
    """Return a durable EPW theme-preference path in the user mods folder."""
    try:
        directory = babase.app.env.python_directory_user
    except Exception:
        directory = None
    if not directory:
        directory = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(directory, _THEME_PREF_FILENAME)


def _valid_theme_preference(theme: Any) -> bool:
    return (isinstance(theme, str)
            and theme in set(THEMES) | {'Custom', 'Holiday'})


def _normalize_theme_name(theme: Any) -> Any:
    """Map the old saved seasonal theme name to its current neutral name."""
    return 'Winter' if theme == 'Holiday' else theme


def _winter_menu_enabled() -> bool:
    """Return whether the independent winter main-menu scene is enabled."""
    config = babase.app.config
    if _CFG_WINTER_MENU in config:
        return bool(config.get(_CFG_WINTER_MENU, True))
    return bool(config.get(_CFG_LEGACY_HOLIDAY_MENU, True))


def _save_theme_preference(theme: str) -> bool:
    """Atomically save a validated theme preference for the next launch."""
    theme = _normalize_theme_name(theme)
    if not _valid_theme_preference(theme):
        raise ValueError('Unknown EPW theme preference')
    path = _theme_preference_path()
    directory = os.path.dirname(path)
    temp_path = None
    try:
        os.makedirs(directory, exist_ok=True)
        with tempfile.NamedTemporaryFile(
                'w', encoding='utf-8', dir=directory,
                prefix='.epw-theme-', suffix='.tmp', delete=False) as stream:
            temp_path = stream.name
            json.dump({
                'format': _THEME_PREF_FORMAT,
                'version': _THEME_PREF_VERSION,
                'theme': theme,
            }, stream, separators=(',', ':'))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_path, path)
        return True
    except Exception:
        if temp_path is not None:
            try:
                os.unlink(temp_path)
            except OSError:
                pass
        _winter_diagnostic(
            'could not write the durable theme preference; '
            'the BombSquad app setting remains the fallback')
        return False


def _restore_theme_preference() -> str:
    """Restore the EPW theme before main-menu visual hooks are installed."""
    config = babase.app.config
    config_theme = _normalize_theme_name(
        config.get(_CFG_THEME, 'Aurora'))
    if not _valid_theme_preference(config_theme):
        config_theme = 'Aurora'

    theme = config_theme
    source = 'BombSquad app config'
    preference_exists = False
    preference_needs_migration = False
    try:
        with open(_theme_preference_path(), 'r', encoding='utf-8') as stream:
            preference_exists = True
            payload = json.load(stream)
        if (not isinstance(payload, dict)
                or set(payload) != {'format', 'version', 'theme'}
                or payload.get('format') != _THEME_PREF_FORMAT
                or type(payload.get('version')) is not int
                or payload.get('version') != _THEME_PREF_VERSION
                or not _valid_theme_preference(payload.get('theme'))):
            raise ValueError('Invalid EPW theme preference')
        theme = _normalize_theme_name(payload['theme'])
        preference_needs_migration = theme != payload['theme']
        source = 'EPW preference file'
    except FileNotFoundError:
        source = 'BombSquad app config (initial preference)'
    except Exception:
        source = 'BombSquad app config (EPW preference fallback)'
        if preference_exists:
            _winter_diagnostic(
                'invalid saved theme preference; using app config')
        else:
            _winter_diagnostic(
                'could not read theme preference; using app config')

    if config.get(_CFG_THEME) != theme:
        config[_CFG_THEME] = theme
        try:
            config.commit()
        except Exception:
            _print_exception('Could not sync the restored EPW theme to app config')

    if not preference_exists or 'fallback' in source or preference_needs_migration:
        if _save_theme_preference(theme):
            source += ('; EPW preference file migrated'
                       if preference_needs_migration
                       else '; EPW preference file seeded')

    if (_CFG_WINTER_MENU not in config
            and _CFG_LEGACY_HOLIDAY_MENU in config):
        config[_CFG_WINTER_MENU] = bool(
            config.get(_CFG_LEGACY_HOLIDAY_MENU, True))
        try:
            config.commit()
        except Exception:
            _print_exception('Could not migrate the Winter menu setting')

    _winter_diagnostic(f'active theme: {theme} (source: {source})')
    return theme


def _get_theme(name: str) -> Dict[str, Any]:
    name = _normalize_theme_name(name)
    th = THEMES.get(name)
    if th is not None:
        return th
    a, b = THEMES['Aurora']['a'], THEMES['Aurora']['b']
    try:
        saved = babase.app.config.get('PartyWindow_Wave_Colors')
        if (isinstance(saved, (list, tuple)) and len(saved) == 2
                and all(isinstance(c, (list, tuple)) and len(c) == 3 for c in saved)):
            a = tuple(float(x) for x in saved[0])
            b = tuple(float(x) for x in saved[1])
    except Exception:
        pass
    return dict(a=a, b=b, mode='wave', tex=('star', 'circleSoft'), dir=1)


def _theme_rgb(theme: Dict[str, Any], elapsed: float, speed: float = 1.0):
    period = 4.0 / max(0.25, speed)
    if theme.get('mode') == 'rainbow':
        h = (elapsed / (period * 2.5)) % 1.0
        s, v = 0.80, 0.95
    else:
        phase = (elapsed % period) / period
        t = (1 - math.cos(phase * 2 * math.pi)) / 2
        h_a, s_a, v_a = colorsys.rgb_to_hsv(*theme['a'])
        h_b, s_b, v_b = colorsys.rgb_to_hsv(*theme['b'])
        dh = h_b - h_a
        if dh > 0.5:
            dh -= 1.0
        elif dh < -0.5:
            dh += 1.0
        h = (h_a + dh * t) % 1.0
        s = s_a + (s_b - s_a) * t
        v = v_a + (v_b - v_a) * t
    v = min(1.0, v * (0.94 + 0.06 * math.sin(elapsed * 2.3)))
    return colorsys.hsv_to_rgb(h, s, v)


def _accent(rgb, sat: float = 0.55, val: float = 0.88):
    h, s, _v = colorsys.rgb_to_hsv(*rgb)
    return colorsys.hsv_to_rgb(h, min(1.0, 0.25 + s * sat), val)


def _light(rgb, k: float = 0.5):
    h, s, _v = colorsys.rgb_to_hsv(*rgb)
    return colorsys.hsv_to_rgb(h, s * k, 1.0)


def _fmt_dur(sec: float) -> str:
    m, s = divmod(int(max(0, sec)), 60)
    h, m = divmod(m, 60)
    return f'{h}:{m:02d}:{s:02d}' if h else f'{m:02d}:{s:02d}'


def _ago(ts: float) -> str:
    if not ts:
        return ''
    d = time.time() - ts
    if d < 45:
        return 'just now'
    if d < 3600:
        return f'{int(d // 60)}m ago'
    if d < 86400:
        return f'{int(d // 3600)}h ago'
    return f'{int(d // 86400)}d ago'


class _FXLayer:

    N_PART = 14
    N_ORB = 5
    N_TWINKLE = 16
    N_RING = 3
    N_BURST = 14
    TAIL = 0.20

    def __init__(self, root: bui.Widget, width: float, height: float,
                 level: int, theme: Dict[str, Any],
                 halos: Optional[List[Any]] = None,
                 rim: Optional[List[Tuple[float, float]]] = None) -> None:
        self._w = float(width)
        self._h = float(height)
        self._level = level
        self._theme = theme
        self._n = 0
        self._rnd = random.Random()
        self._last_pulse = -9.0
        w, h = self._w, self._h
        rnd = random.Random(7)
        soft = bui.gettexture('circleSoft')
        star = bui.gettexture('star')

        def img(tex, size=(10, 10)):
            return bui.imagewidget(parent=root, position=(0, 0), size=size,
                                   texture=tex, color=(1, 1, 1), opacity=0.0)

        self._orbs: List[Dict[str, Any]] = []
        for i in range(self.N_ORB):
            self._orbs.append(dict(
                x=rnd.uniform(0.15, 0.85) * w, y=rnd.uniform(0.2, 0.8) * h,
                r=rnd.uniform(50, 100), fx=rnd.uniform(0.12, 0.3),
                fy=rnd.uniform(0.1, 0.25), ph=rnd.uniform(0, 6.28), w=img(soft)))
        self._twk: List[Dict[str, Any]] = []
        for i in range(self.N_TWINKLE):
            self._twk.append(dict(
                x=rnd.uniform(0.06, 0.94) * w, y=rnd.uniform(0.08, 0.92) * h,
                s=rnd.uniform(5, 10), f=rnd.uniform(0.6, 1.8),
                ph=rnd.uniform(0, 6.28), op=-1.0, w=img(star)))

        self._glow = bui.imagewidget(
            parent=root, position=(w * 0.12, h - 80), size=(w * 0.76, 90),
            texture=soft, color=(1, 1, 1), opacity=0.0)
        self._shine = bui.imagewidget(
            parent=root, position=(-80, 6), size=(46, h - 12),
            texture=bui.gettexture('softRectVertical'), color=(1, 1, 1),
            opacity=0.0)
        self._tshine = bui.imagewidget(
            parent=root, position=(-80, h - 62), size=(30, 46),
            texture=bui.gettexture('softRectVertical'), color=(1, 1, 1),
            opacity=0.0)
        self._tshine_on = False

        self._halos: List[Dict[str, Any]] = []
        for cx, cy, sz in (halos or []):
            self._halos.append(dict(x=cx, y=cy, s=sz, w=img(soft, (sz, sz))))

        self._dots: List[Dict[str, Any]] = []
        for i, (u, v) in enumerate(rim or []):
            x, y = u * w, v * h
            bloom = None
            if i % 2 == 0:
                bloom = bui.imagewidget(
                    parent=root, position=(x - 9, y - 9), size=(18, 18),
                    texture=soft, color=(1, 1, 1), opacity=0.0)
            self._dots.append(dict(x=x, y=y, op=-1.0, bloom=bloom, w=None))
        for d in self._dots:
            d['w'] = bui.imagewidget(
                parent=root, position=(d['x'] - 3, d['y'] - 3), size=(6, 6),
                texture=soft, color=(1, 1, 1), opacity=0.0)

        self._parts: List[Dict[str, Any]] = []
        for i in range(self.N_PART):
            self._parts.append(dict(
                x=rnd.uniform(0.07, 0.93) * w,
                speed=rnd.uniform(0.035, 0.10), off=rnd.random(),
                amp=rnd.uniform(4, 18), freq=rnd.uniform(0.6, 1.8),
                ph=rnd.uniform(0, 6.28), size=rnd.uniform(9, 22),
                maxop=rnd.uniform(0.35, 0.8), tex_i=i, w=img(soft, (12, 12))))

        self._shoot_w = [img(star, (14, 14)), img(soft, (10, 10)),
                         img(soft, (8, 8)), img(soft, (6, 6))]
        self._shoot: Optional[Dict[str, float]] = None
        self._next_shoot = 3.0

        self._rings = [dict(t0=None, x=0.0, y=0.0,
                            w=bui.imagewidget(
                                parent=root, position=(0, 0), size=(20, 20),
                                texture=bui.gettexture('circleOutline'),
                                color=(1, 1, 1), opacity=0.0))
                       for _ in range(self.N_RING)]
        self._bursts = [dict(t0=None, x=0.0, y=0.0, vx=0.0, vy=0.0,
                             col=(1, 1, 1), w=img(star if i % 2 else soft, (12, 12)))
                        for i in range(self.N_BURST)]
        self.set_theme(theme)
        self.set_level(level)

    def set_theme(self, theme: Dict[str, Any]) -> None:
        self._theme = theme
        texs = theme.get('tex') or ('circleSoft',)
        for p in self._parts:
            try:
                bui.imagewidget(edit=p['w'],
                                texture=bui.gettexture(texs[p['tex_i'] % len(texs)]))
            except Exception:
                pass

    def _hi_widgets(self):
        wl = [o['w'] for o in self._orbs] + [t['w'] for t in self._twk]
        wl += [hh['w'] for hh in self._halos] + list(self._shoot_w)
        wl += [d['bloom'] for d in self._dots if d['bloom'] is not None]
        wl.append(self._tshine)
        return wl

    def set_level(self, level: int) -> None:
        self._level = level
        hide = []
        if level <= 0:
            hide += self._hi_widgets() + [self._glow, self._shine]
            hide += [p['w'] for p in self._parts] + [d['w'] for d in self._dots]
            hide += [r['w'] for r in self._rings] + [b['w'] for b in self._bursts]
            self._shoot = None
            for r in self._rings:
                r['t0'] = None
            for b in self._bursts:
                b['t0'] = None
        else:
            if level < 2:
                hide += self._hi_widgets()
                self._shoot = None
                self._tshine_on = False
                for b in self._bursts:
                    b['t0'] = None
                hide += [b['w'] for b in self._bursts]
            hide += [p['w'] for p in self._parts[self._active_count():]]
        for d in self._dots:
            d['op'] = -1.0
        for t in self._twk:
            t['op'] = -1.0
        for wd in hide:
            try:
                bui.imagewidget(edit=wd, opacity=0.0)
            except Exception:
                pass

    def _active_count(self) -> int:
        return 0 if self._level <= 0 else (6 if self._level == 1 else self.N_PART)

    def pulse(self, x: Optional[float] = None, y: Optional[float] = None) -> None:
        if self._level <= 0:
            return
        now = time.time() - _FX_T0
        if now - self._last_pulse < 0.35:
            return
        self._last_pulse = now
        ring = min(self._rings, key=lambda r: -1.0 if r['t0'] is None else r['t0'])
        ring.update(t0=now, x=self._w / 2 if x is None else x,
                    y=self._h / 2 if y is None else y)

    def burst(self, x: Optional[float] = None, y: Optional[float] = None) -> None:
        if self._level < 2:
            return
        now = time.time() - _FX_T0
        cx = self._w / 2 if x is None else x
        cy = self._h * 0.6 if y is None else y
        rnd = self._rnd
        for b in self._bursts:
            a = rnd.uniform(0, 6.283)
            sp = rnd.uniform(70, 200)
            b.update(t0=now, x=cx, y=cy, vx=math.cos(a) * sp, vy=math.sin(a) * sp,
                     col=colorsys.hsv_to_rgb(rnd.random(), 0.55, 1.0))

    def tick(self, elapsed: float, rgb, speed: float) -> None:
        if self._level <= 0:
            return
        self._n += 1
        n = self._n
        w, h = self._w, self._h
        hi = self._level >= 2
        light = _light(rgb, 0.45)
        pulse = (1 + math.sin(elapsed * 1.6 * speed)) / 2
        ih = colorsys.rgb_to_hsv(*light)[0]

        bui.imagewidget(edit=self._glow, color=light, opacity=0.12 + 0.22 * pulse)
        sx = ((elapsed * 0.13 * speed) % 1.6 - 0.3) * w
        bui.imagewidget(edit=self._shine, position=(sx, 6), opacity=0.07)

        if n % (2 if hi else 3) == 0:
            cnt = len(self._dots)
            base = 0.30 + 0.10 * pulse
            h1 = (elapsed * 0.10 * speed) % 1.0
            h2 = (h1 + 0.5) % 1.0
            recolor = (n % 12 == 0)
            for i, d in enumerate(self._dots):
                t = i / cnt
                k = 0.0
                for head in (h1, h2):
                    dist = (head - t) % 1.0
                    if dist < self.TAIL:
                        k = max(k, (1.0 - dist / self.TAIL) ** 1.6)
                op = base + (0.98 - base) * k
                if k > 0.0 or abs(op - d['op']) > 0.02 or recolor:
                    sz = 6.0 + 5.0 * k
                    col = tuple(c + (1.0 - c) * 0.75 * k for c in light)
                    bui.imagewidget(
                        edit=d['w'], position=(d['x'] - sz / 2, d['y'] - sz / 2),
                        size=(sz, sz), color=col, opacity=op)
                    if hi and d['bloom'] is not None:
                        bs_ = 16.0 + 16.0 * k
                        bui.imagewidget(
                            edit=d['bloom'],
                            position=(d['x'] - bs_ / 2, d['y'] - bs_ / 2),
                            size=(bs_, bs_), color=light,
                            opacity=0.05 + 0.30 * k)
                    d['op'] = op

        direction = self._theme.get('dir', 1)
        span = h - 2 * 17 - 20
        for p in self._parts[:self._active_count()]:
            prog = (p['off'] + elapsed * p['speed'] * speed) % 1.0
            if direction < 0:
                prog = 1.0 - prog
            sz = p['size'] * (0.75 + 0.25 * math.sin(elapsed * 2 + p['ph']))
            x = p['x'] + math.sin(elapsed * p['freq'] + p['ph']) * p['amp']
            y = 17 + 10 + prog * span
            op = math.sin(math.pi * min(1.0, max(0.0, prog))) * p['maxop']
            bui.imagewidget(edit=p['w'], position=(x - sz / 2, y - sz / 2),
                            size=(sz, sz), opacity=op, color=light)

        for r in self._rings:
            if r['t0'] is None:
                continue
            age = elapsed - r['t0']
            if age >= 1.2:
                r['t0'] = None
                bui.imagewidget(edit=r['w'], opacity=0.0)
                continue
            f = age / 1.2
            sz = 30 + f * max(w, h) * 0.95
            bui.imagewidget(edit=r['w'], position=(r['x'] - sz / 2, r['y'] - sz / 2),
                            size=(sz, sz), color=light, opacity=0.65 * (1 - f) ** 1.5)

        if not hi:
            return

        if n % 2 == 0:
            for i, o in enumerate(self._orbs):
                x = o['x'] + math.sin(elapsed * o['fx'] + o['ph']) * 45
                y = o['y'] + math.cos(elapsed * o['fy'] + o['ph']) * 30
                sz = o['r'] * (1 + 0.08 * math.sin(elapsed * 0.9 + o['ph']))
                hh, ss, _vv = colorsys.rgb_to_hsv(*light)
                col = colorsys.hsv_to_rgb((hh + 0.07 * i) % 1.0, min(1.0, ss + 0.3), 1.0)
                bui.imagewidget(
                    edit=o['w'], position=(x - sz / 2, y - sz / 2), size=(sz, sz),
                    color=col,
                    opacity=0.05 + 0.05 * (1 + math.sin(elapsed * 0.6 + o['ph'])) / 2)
            for t in self._twk:
                k = max(0.0, math.sin(elapsed * t['f'] + t['ph'])) ** 3
                op = 0.05 + 0.75 * k
                if abs(op - t['op']) > 0.04:
                    sz = t['s'] * (0.7 + 0.5 * k)
                    bui.imagewidget(
                        edit=t['w'], position=(t['x'] - sz / 2, t['y'] - sz / 2),
                        size=(sz, sz), color=light, opacity=op)
                    t['op'] = op

        for i, hl in enumerate(self._halos):
            ph = math.sin(elapsed * 2.2 * speed + i * 1.3)
            sz = hl['s'] * (1 + 0.10 * ph)
            bui.imagewidget(
                edit=hl['w'], position=(hl['x'] - sz / 2, hl['y'] - sz / 2),
                size=(sz, sz), color=light, opacity=0.10 + 0.14 * (1 + ph) / 2)

        cyc = ((elapsed * speed) % 7.0) / 7.0
        if cyc < 0.22:
            f = cyc / 0.22
            bui.imagewidget(edit=self._tshine, position=(w * 0.2 + f * w * 0.6, h - 62),
                            color=(1, 1, 1), opacity=0.30 * math.sin(math.pi * f))
            self._tshine_on = True
        elif self._tshine_on:
            bui.imagewidget(edit=self._tshine, opacity=0.0)
            self._tshine_on = False

        sh = self._shoot
        if sh is None:
            if elapsed >= self._next_shoot:
                rn = self._rnd
                self._shoot = dict(t0=elapsed, x=rn.uniform(0.08, 0.5) * w,
                                   y=rn.uniform(0.7, 0.95) * h,
                                   vx=rn.uniform(260, 340), vy=-rn.uniform(120, 190))
        else:
            age = elapsed - sh['t0']
            if age > 1.0:
                for wd in self._shoot_w:
                    bui.imagewidget(edit=wd, opacity=0.0)
                self._shoot = None
                self._next_shoot = elapsed + self._rnd.uniform(5.0, 10.0)
            else:
                for j, wd in enumerate(self._shoot_w):
                    a = age - 0.05 * j
                    if a < 0:
                        continue
                    x = sh['x'] + sh['vx'] * a
                    y = sh['y'] + sh['vy'] * a
                    sz = (14, 10, 8, 6)[j]
                    bui.imagewidget(
                        edit=wd, position=(x - sz / 2, y - sz / 2), color=light,
                        opacity=(1 - age) * (0.95, 0.55, 0.35, 0.2)[j])

        for b in self._bursts:
            if b['t0'] is None:
                continue
            age = elapsed - b['t0']
            if age >= 1.1:
                b['t0'] = None
                bui.imagewidget(edit=b['w'], opacity=0.0)
                continue
            x = b['x'] + b['vx'] * age
            y = b['y'] + b['vy'] * age - 70.0 * age * age
            sz = 16 * (1 - 0.4 * age / 1.1)
            bui.imagewidget(edit=b['w'], position=(x - sz / 2, y - sz / 2),
                            size=(sz, sz), color=b['col'],
                            opacity=0.9 * (1 - age / 1.1) ** 1.2)


def _srv_key(addr, port) -> str:
    return f'{str(addr).strip()}@{int(port)}'


def _hist() -> Dict[str, Any]:
    cfg = babase.app.config
    h = cfg.get(_CFG_HISTORY)
    if not isinstance(h, dict):
        h = {}
        cfg[_CFG_HISTORY] = h
    return h


def history_record(addr, port, name: Optional[str] = None,
                   joined: bool = True) -> Optional[Dict[str, Any]]:
    try:
        addr = str(addr).strip()
        port = int(port)
        if not addr:
            return None
        h = _hist()
        key = _srv_key(addr, port)
        now = time.time()
        e = h.get(key)
        if not isinstance(e, dict):
            e = dict(addr=addr, port=port, name=(name or addr),
                     first=now, last=now, count=0)
            h[key] = e
        if joined:
            e['count'] = int(e.get('count', 0)) + 1
            e['last'] = now
        if name and name != e.get('name'):
            e['name'] = name
        babase.app.config.commit()
        return e
    except Exception:
        _print_exception('history_record failed')
        return None


def _saved_servers() -> Dict[str, Any]:
    cfg = babase.app.config
    s = cfg.get('Saved Servers')
    if not isinstance(s, dict):
        s = {}
        cfg['Saved Servers'] = s
    return s


def _find_favorite(addr, port) -> Optional[str]:
    addr = str(addr).strip()
    for k, v in _saved_servers().items():
        try:
            if (isinstance(v, dict) and str(v.get('addr', '')).strip() == addr
                    and int(v.get('port', -1)) == int(port)):
                return k
        except Exception:
            continue
    return None


def favorites_save(addr, port, name: str):
    addr = str(addr).strip()
    port = int(port)
    name = (name or '').strip() or addr
    saved = _saved_servers()
    k = _find_favorite(addr, port)
    if k is not None:
        old = str(saved[k].get('name', ''))
        if name != old:
            saved[k]['name'] = name
            babase.app.config.commit()
            return 'renamed', old
        return 'exists', old
    saved[_srv_key(addr, port)] = {'addr': addr, 'port': port, 'name': name}
    babase.app.config.commit()
    return 'added', ''


_PING_CACHE: Dict[str, Dict[str, Any]] = {}
_PING_SEM = threading.BoundedSemaphore(6)


def _ping_once(addr: str, port: int, tries: int = 3,
               timeout: float = 1.0) -> Optional[float]:
    sock = None
    try:
        infos = socket.getaddrinfo(addr, int(port), 0, socket.SOCK_DGRAM)
        fam, _typ, _proto, _cn, sockaddr = infos[0]
        sock = socket.socket(fam, socket.SOCK_DGRAM)
        sock.settimeout(timeout)
        sock.connect(sockaddr)
        for _i in range(tries):
            t0 = time.time()
            sock.send(b'\x0b')
            try:
                res = sock.recv(10)
            except Exception:
                res = None
            if res == b'\x0c':
                return (time.time() - t0) * 1000.0
    except Exception:
        pass
    finally:
        try:
            if sock is not None:
                sock.close()
        except Exception:
            pass
    return None


def _ping_worker(addr: str, port: int, key: str) -> None:
    with _PING_SEM:
        ms = _ping_once(addr, port)
    _PING_CACHE[key] = dict(ms=ms, t=time.time(), busy=False)


def _ping_async(addr, port, force: bool = False) -> None:
    try:
        key = _srv_key(addr, port)
        cur = _PING_CACHE.get(key)
        if cur is not None and (cur.get('busy') or
                                (not force and time.time() - cur.get('t', 0) < 20)):
            return
        _PING_CACHE[key] = dict(ms=None, t=time.time(), busy=True)
        threading.Thread(target=_ping_worker, args=(str(addr), int(port), key),
                         daemon=True).start()
    except Exception:
        pass


def _ping_text(key: str):
    c = _PING_CACHE.get(key)
    if c is None:
        return '', None
    if c.get('busy'):
        return '...', None
    if c.get('ms') is None:
        return 'timeout', (1.0, 0.35, 0.35)
    return f"{int(c['ms'])} ms", _get_ping_color(c['ms'])


def _is_ip_literal(s: str) -> bool:
    for fam in (socket.AF_INET, socket.AF_INET6):
        try:
            socket.inet_pton(fam, s)
            return True
        except Exception:
            pass
    return False


def _hsv(h: float, s: float, v: float):
    return colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)),
                               max(0.0, min(1.0, v)))


def _palette(rgb) -> Dict[str, Any]:
    h, s, _v = colorsys.rgb_to_hsv(*rgb)
    s = min(1.0, 0.15 + s * 0.8)
    return dict(
        body=_hsv(h, s * 0.9, 0.13), card=_hsv(h, s * 0.8, 0.21),
        head=_hsv(h, s * 0.8, 0.29), field=_hsv(h, s * 0.8, 0.10),
        edge=_hsv(h, s * 0.65, 0.72), edge_dim=_hsv(h, s * 0.65, 0.46),
        accent=_accent(rgb), light=_light(rgb, 0.45), text=_light(rgb, 0.16),
        tex=_hsv(h, 0.30 + s * 0.6, 1.0))


def _kind_colors(pal: Dict[str, Any]) -> Dict[str, Any]:
    return {'body': (pal['body'], pal['edge']),
            'card': (pal['card'], pal['edge_dim']),
            'head': (pal['head'], pal['edge']),
            'field': (pal['field'], pal['edge_dim'])}


_CFG_TEXTURE = 'BetterParty_Texture'
_CFG_TEXTURE_NAME = 'BetterParty_TextureName'
_TEXTURE_NAME_CHOICE = '__texture_name__'
_TEXTURES = [('Off', None, 0.0), ('Sky', 'menuBG', 1.0),
             ('Dusk', 'alwaysLandBGColor', 1.1), ('Mist', 'tipTopBGColor', 0.65),
             ('Haze', 'doomShroomBGColor', 1.4), ('Swirl', 'smoke', 0.55)]
_TEX_NAMES = [t[0] for t in _TEXTURES]
_TEX_OPACITY = {'body': 1.0, 'head': 1.0, 'card': 1.0, 'field': 1.0, 'panel': 1.0}
_tex_layers: List[Tuple[Any, str, int]] = []


def _tex_forget_parent(parent: Any) -> None:
    """Drop global references to texture widgets owned by a closing window."""
    parent_id = id(parent)
    _tex_layers[:] = [(wd, kind, owner_id)
                      for wd, kind, owner_id in _tex_layers
                      if owner_id != parent_id]



def _tex_custom_name() -> str:
    return str(babase.app.config.get(_CFG_TEXTURE_NAME, '') or '').strip()


def _tex_choice() -> str:
    name = babase.app.config.get(_CFG_TEXTURE, 'Sky')
    if name == 'Custom' and _tex_custom_name():
        return 'Custom'
    return name if name in _TEX_NAMES else 'Sky'


def _tex_display_name() -> str:
    """Compact texture label for menus; full value remains in the editor."""
    if _tex_choice() == 'Custom':
        name = _tex_custom_name()
        return ('Custom' if not name else name[:22])
    return _tex_choice()


def _tex_state(kind: str) -> Tuple[Any, float]:
    selected = _tex_choice()
    if selected == 'Custom':
        asset = _tex_custom_name()
        if asset:
            try:
                return bui.gettexture(asset), min(1.0, _TEX_OPACITY[kind])
            except Exception:
                # An unavailable custom asset should never break the PartyWindow.
                pass
        return bui.gettexture('white'), 0.0
    for name, asset, gain in _TEXTURES:
        if name == selected:
            if asset is None:
                return bui.gettexture('white'), 0.0
            return bui.gettexture(asset), min(1.0, _TEX_OPACITY[kind] * gain)
    return bui.gettexture('white'), 0.0


def _tex_make(parent: bui.Widget, x: float, y: float, w: float, h: float,
              kind: str, tint=(1.0, 1.0, 1.0)) -> bui.Widget:
    tex, op = _tex_state(kind)
    wd = bui.imagewidget(
        parent=parent, position=(x, y), size=(max(1.0, w), max(1.0, h)),
        texture=tex, color=tint, opacity=op)
    if len(_tex_layers) > 150:
        _tex_layers[:] = [(a, k, owner_id)
                          for a, k, owner_id in _tex_layers if a.exists()]
    _tex_layers.append((wd, kind, id(parent)))
    return wd


def _tex_refresh() -> None:
    keep = []
    for wd, kind, owner_id in _tex_layers:
        try:
            if not wd.exists():
                continue
            tex, op = _tex_state(kind)
            bui.imagewidget(edit=wd, texture=tex, opacity=op,
                            color=(1.0, 1.0, 1.0))
            keep.append((wd, kind, owner_id))
        except Exception:
            pass
    _tex_layers[:] = keep


class _RRect:

    def __init__(self, parent: bui.Widget, x: float, y: float, w: float,
                 h: float, r: float, color=(1, 1, 1)) -> None:
        r = max(1.0, min(r, w / 2.0, h / 2.0))
        white = bui.gettexture('white')
        disc = bui.gettexture('circle')
        self.parts: List[bui.Widget] = []

        def add(px, py, pw, ph, tex):
            self.parts.append(bui.imagewidget(
                parent=parent, position=(px, py), size=(pw, ph),
                texture=tex, color=color, opacity=1.0))

        add(x + r, y, w - 2 * r, h, white)
        add(x, y + r, r, h - 2 * r, white)
        add(x + w - r, y + r, r, h - 2 * r, white)
        tile = 2 * r / 0.97
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            add(cx - tile / 2, cy - tile / 2, tile, tile, disc)

    def recolor(self, rgb) -> None:
        for p in self.parts:
            bui.imagewidget(edit=p, color=rgb)


class _Card:

    def __init__(self, parent, x, y, w, h, r, bw: float = 1.6,
                 kind: Optional[str] = None, use_texture: bool = False) -> None:
        self.edge = _RRect(parent, x, y, w, h, r)
        self.fill = _RRect(parent, x + bw, y + bw, w - 2 * bw, h - 2 * bw,
                           max(1.0, r - bw))
        self.tex = None
        # Modal dialogs can opt out so a character/scene texture selected for
        # the PartyWindow cannot bleed into their controls or button area.
        if use_texture and kind in _TEX_OPACITY:
            d = bw + 0.3 * r + 0.8
            self.tex = _tex_make(parent, x + d, y + d, w - 2 * d, h - 2 * d,
                                 kind)

    def recolor(self, edge, fill, tint=None) -> None:
        self.edge.recolor(edge)
        self.fill.recolor(fill)
        if self.tex is not None:
            # Preserve the source texture's actual RGB values.  The old palette
            # tint was recolouring custom assets (and washing out character art).
            image_tint = (1.0, 1.0, 1.0) if _tex_choice() != 'Off' else (
                tint if tint is not None else (1.0, 1.0, 1.0))
            bui.imagewidget(edit=self.tex, color=image_tint)


# ---------------------------------------------------------------------------
# EPW surface buttons
# ---------------------------------------------------------------------------
# These use ordinary BombSquad selectable text-widgets over rounded image
# surfaces instead of buttonwidget's separate native face layer.  The latter
# is what produced the black rectangular centre on some Android builds.
_SURFACE_BUTTONS: weakref.WeakValueDictionary[int, Any] = weakref.WeakValueDictionary()

# BombSquad's PartyWindow factory does not guarantee a strong Python reference
# to the returned Window object for the full lifetime of its widget tree. The
# custom surface buttons intentionally weak-reference bound callbacks to avoid
# widget/window retain cycles, so keep the active PartyWindow alive explicitly
# until its close path has detached those callbacks.
_ACTIVE_PARTY_WINDOW: Any = None


def _weak_method_call(obj: Any, method_name: str, *args: Any) -> Any:
    """Return a callback which does not keep its owner alive."""
    obj_ref = weakref.ref(obj)

    def _call(*_ignored: Any, **_ignored_kw: Any) -> Any:
        target = obj_ref()
        if target is not None:
            return getattr(target, method_name)(*args)
        return None

    return _call


def _weak_call_args(func: Any, owner: Any, *args: Any) -> Any:
    """Call a module-level function with an owner without retaining it."""
    owner_ref = weakref.ref(owner)

    def _call(*_ignored: Any, **_ignored_kw: Any) -> Any:
        target = owner_ref()
        if target is not None and not getattr(target, '_closing', False):
            return func(target, *args)
        return None

    return _call


def _weak_callback(callback: Any) -> Any:
    """Weak-wrap bound methods used by UI widgets."""
    owner = getattr(callback, '__self__', None)
    func = getattr(callback, '__func__', None)
    if owner is None or func is None:
        return callback
    owner_ref = weakref.ref(owner)

    def _call(*args: Any, **kwargs: Any) -> Any:
        target = owner_ref()
        if target is not None:
            return func(target, *args, **kwargs)
        return None

    return _call


def _texture_mode_active() -> bool:
    try:
        return _tex_choice() != 'Off'
    except Exception:
        return False


def _surface_button_palette(base_color=None, text_color=None,
                            edge_color=None, face_color=None,
                            force_colors: bool = False):
    if force_colors:
        edge = edge_color or (0.46, 0.32, 0.29)
        face = face_color or (0.25, 0.16, 0.15)
        ink = text_color or (0.98, 0.96, 0.94)
        return tuple(edge[:3]), tuple(face[:3]), tuple(ink[:3])

    if _texture_mode_active():
        # Neutral warm graphite lets the selected image supply the colour.
        edge = (0.48, 0.40, 0.38)
        face = (0.24, 0.19, 0.18)
        ink = text_color or (0.99, 0.97, 0.95)
        return edge, face, tuple(ink[:3])

    base = tuple((base_color or _palette(_UI_COLOR[0])['accent'])[:3])
    edge = tuple(min(1.0, c * 0.72 + 0.28) for c in base)
    face = tuple(max(0.035, c * 0.43) for c in base)
    ink = text_color or (1.0, 1.0, 1.0)
    return edge, face, tuple(ink[:3])


class _SurfaceButton:
    """Clickable rounded button made from EPW's proven no-black-face style."""

    def __init__(self, parent: bui.Widget, position, size,
                 label: Any = '', on_activate_call: Any = None,
                 color=None, textcolor=None, text_scale: float = 0.82,
                 icon=None, iconscale: float = 1.0,
                 selectable: bool = True, enable_sound: bool = True,
                 edge_color=None, face_color=None,
                 force_colors: bool = False,
                 maxwidth: Optional[float] = None) -> None:
        self._w = float(size[0])
        self._h = float(size[1])
        self._base_color = color
        self._text_color = textcolor
        self._edge_override = edge_color
        self._face_override = face_color
        self._force_colors = force_colors
        self._callback = _weak_callback(on_activate_call)
        self._text_scale = float(text_scale)
        self._icon_texture = icon
        self._iconscale = float(iconscale)
        self._selectable = bool(selectable)
        self._enable_sound = bool(enable_sound)

        ckw = dict(parent=parent, size=size, background=False)
        if position is not None:
            ckw['position'] = position
        self.root = bui.containerwidget(**ckw)

        radius = max(4.0, min(11.0, self._h * 0.34, self._w * 0.18))
        self._edge = _RRect(self.root, 0.0, 0.0, self._w, self._h,
                            radius, color=(0.48, 0.40, 0.38))
        inset = max(1.2, min(2.0, self._h * 0.055))
        self._face = _RRect(
            self.root, inset, inset, self._w - inset * 2,
            self._h - inset * 2, max(2.0, radius - inset),
            color=(0.24, 0.19, 0.18))
        self._icon = None
        self._label = None
        self._build_contents(label, maxwidth)
        self.set_colors()

        # Keep the widget and renderer together; callers can continue passing
        # the actual Widget to bui.widget/containerwidget navigation APIs.
        _SURFACE_BUTTONS[id(self.widget)] = self

    def _build_contents(self, label: Any, maxwidth: Optional[float]) -> None:
        label_is_empty = label is None or label == ''
        if self._icon_texture is not None:
            dim = min(self._w, self._h) * 0.62 * self._iconscale
            dim = max(8.0, min(dim, self._h - 5.0, self._w - 5.0))
            if label_is_empty:
                ix = (self._w - dim) * 0.5
            else:
                ix = 5.0
            self._icon = bui.imagewidget(
                parent=self.root, position=(ix, (self._h - dim) * 0.5),
                size=(dim, dim), texture=self._icon_texture,
                color=(1.0, 1.0, 1.0), opacity=1.0)
            if not label_is_empty:
                text_x = dim + 7.0
                text_w = max(1.0, self._w - text_x - 4.0)
            else:
                text_x, text_w = 0.0, self._w
        else:
            text_x, text_w = 2.0, self._w - 4.0
        self.widget = bui.textwidget(
            parent=self.root,
            position=(text_x, 1.0),
            size=(text_w, self._h - 2.0),
            text='' if label is None else label,
            scale=self._text_scale,
            color=(1.0, 1.0, 1.0),
            maxwidth=(maxwidth if maxwidth is not None else max(1.0, text_w - 4.0)),
            h_align='center', v_align='center',
            shadow=0.35, flatness=0.85,
            selectable=self._selectable,
            autoselect=self._selectable,
            click_activate=self._selectable and self._callback is not None,
            enable_sound=self._enable_sound,
            on_activate_call=self._activate)

    def set_colors(self) -> None:
        edge, face, ink = _surface_button_palette(
            self._base_color, self._text_color,
            self._edge_override, self._face_override,
            self._force_colors)
        self._edge.recolor(edge)
        self._face.recolor(face)
        try:
            bui.textwidget(edit=self.widget, color=ink)
        except Exception:
            pass

    def set_label(self, label: Any) -> None:
        bui.textwidget(edit=self.widget, text='' if label is None else label)

    def set_textcolor(self, color) -> None:
        self._text_color = tuple(color[:3]) if color is not None else None
        self.set_colors()

    def set_color(self, color) -> None:
        self._base_color = tuple(color[:3]) if color is not None else None
        self.set_colors()

    def set_scale(self, scale: float) -> None:
        self._text_scale = float(scale)
        bui.textwidget(edit=self.widget, scale=self._text_scale)

    def set_icon(self, icon) -> None:
        self._icon_texture = icon
        if self._icon is not None:
            if icon is None:
                bui.imagewidget(edit=self._icon, opacity=0.0)
            else:
                bui.imagewidget(edit=self._icon, texture=icon, opacity=1.0)

    def _activate(self) -> None:
        if callable(self._callback):
            self._callback()

    def activate(self) -> None:
        self._activate()

    def dispose(self) -> None:
        """Release callbacks when the owning PartyWindow is closing."""
        self._callback = None
        try:
            bui.textwidget(
                edit=self.widget, on_activate_call=None,
                click_activate=False, selectable=False)
        except Exception:
            pass


def _make_surface_button(parent: bui.Widget, position, size,
                         label: Any = '', on_activate_call: Any = None,
                         color=None, textcolor=None, text_scale: float = 0.82,
                         icon=None, iconscale: float = 1.0,
                         selectable: bool = True, enable_sound: bool = True,
                         edge_color=None, face_color=None,
                         force_colors: bool = False,
                         maxwidth: Optional[float] = None) -> bui.Widget:
    return _SurfaceButton(
        parent, position, size, label, on_activate_call,
        color, textcolor, text_scale, icon, iconscale, selectable,
        enable_sound, edge_color, face_color, force_colors,
        maxwidth).widget


def _surface_button_object(widget) -> Optional[_SurfaceButton]:
    item = _SURFACE_BUTTONS.get(id(widget))
    if item is not None and item.widget is widget:
        return item
    return None


def _surface_button_forget(widget) -> None:
    """Remove a surface button's callback and weak registry entry."""
    key = id(widget)
    item = _SURFACE_BUTTONS.get(key)
    if item is not None and item.widget is widget:
        item.dispose()
    _SURFACE_BUTTONS.pop(key, None)


def _surface_button_edit(widget, **kwargs):
    obj = _surface_button_object(widget)
    if obj is None:
        return bui.buttonwidget(edit=widget, **kwargs)
    if 'label' in kwargs:
        obj.set_label(kwargs.pop('label'))
    if 'color' in kwargs:
        obj.set_color(kwargs.pop('color'))
    if 'textcolor' in kwargs:
        obj.set_textcolor(kwargs.pop('textcolor'))
    if 'text_scale' in kwargs:
        obj.set_scale(kwargs.pop('text_scale'))
    if 'icon' in kwargs:
        obj.set_icon(kwargs.pop('icon'))
    if kwargs:
        # Preserve compatibility for any uncommon edit fields.
        return bui.textwidget(edit=widget, **kwargs)
    return widget


def _surface_button_activate(widget) -> None:
    obj = _surface_button_object(widget)
    if obj is not None:
        obj.activate()
        return
    try:
        widget.activate()
    except Exception:
        pass


class _EPWPopupMenuWindow(PopupWindow):
    """Responsive EPW popup using rounded surface buttons and a clean frame.

    User-selected PartyWindow textures are deliberately not painted over
    popup menus: character/store textures can be full-scene images and create
    oversized black blobs behind the menu. Menus keep their own compact UI.
    """

    _HEADINGS = {
        'style': 'PARTY STYLE',
        'theme': 'COLOR THEMES',
        'texture': 'MENU TEXTURE',
        'menu': 'PARTY OPTIONS',
        'member': 'PLAYER ACTIONS',
        'quick': 'QUICK MESSAGES',
        'cmds': 'CHAT COMMANDS',
        'quick_rm': 'REMOVE QUICK MESSAGE',
        'cmds_rm': 'REMOVE CHAT COMMAND',
        'msg_menu': 'MESSAGE OPTIONS',
        'trans_lang': 'TRANSLATION LANGUAGE',
    }

    def __init__(self, position, choices, current_choice, *, delegate,
                 choices_display=None, scale=1.0, width=230.0,
                 maxwidth=260.0):
        self._transitioning_out = False
        self._delegate = weakref.ref(delegate)
        self._choices = list(choices)
        self._current_choice = current_choice
        if not self._choices:
            raise TypeError('Must pass at least one choice')

        displays = list(choices_display or [])
        if displays and len(displays) != len(self._choices):
            displays = []
        self._display = []
        for i, choice in enumerate(self._choices):
            value = displays[i] if displays else choice
            try:
                value = value.evaluate()
            except Exception:
                value = str(value)
            self._display.append(str(value))

        # Keep menus compact on phones. PopupWindow also performs a final
        # safe scale/clamp against bui.uibounds(), so this is a logical-size
        # cap and not a pixel-size assumption.
        width_cap = max(220.0, min(float(maxwidth or 260.0), 270.0))
        # Popup sizing does not need exact font metrics. Calling the native
        # string-width routine here can trigger a cold Android font load and
        # stall the logic thread when long/emoji labels are first displayed.
        # Use a conservative character-width estimate; the popup is clamped
        # below and button labels have their own maxwidth.
        measured = max((len(value) * 7.0 for value in self._display),
                       default=0.0)
        desired = max(float(width), min(width_cap, measured) + 48.0)
        self._width = min(318.0, max(230.0, desired))

        self._use_scroll = len(self._choices) > 7
        self._header_h = 40.0
        self._height = (318.0 if self._use_scroll
                        else 54.0 + len(self._choices) * 34.0)
        self._height = max(92.0, self._height)

        # The popup itself uses its own neutral EPW frame. Never use the
        # selected background texture here; many valid BS textures are large
        # character/environment images rather than panel materials.
        if _texture_mode_active():
            bg = (0.16, 0.12, 0.115)
            edge = (0.50, 0.40, 0.37)
            inner = (0.20, 0.15, 0.14)
        else:
            pal = _palette(_UI_COLOR[0])
            bg = pal['body']
            edge = pal['edge']
            inner = pal['card']

        super().__init__(
            position, size=(self._width, self._height), scale=scale,
            darken_behind=False, bg_color=bg)
        bui.containerwidget(
            edit=self.root_widget, on_outside_click_call=None)
        try:
            bui.containerwidget(edit=self.root_widget, background=False)
        except Exception:
            _print_exception('Popup frame: could not disable stock background')

        # Three restrained rounded layers give the menu a deliberate frame
        # without a texture image or square black backing.
        _RRect(self.root_widget, 0.0, 0.0, self._width, self._height,
               16.0, color=edge)
        _RRect(self.root_widget, 2.0, 2.0,
               self._width - 4.0, self._height - 4.0,
               14.0, color=inner)
        _RRect(self.root_widget, 4.0, 4.0,
               self._width - 8.0, self._height - 8.0,
               12.0, color=bg)

        popup_type = getattr(delegate, '_popup_type', 'menu')
        heading = _T('hd_' + popup_type) if ('hd_' + popup_type) in _I18N else _T('hd_default')
        self._heading_widget = bui.textwidget(
            parent=self.root_widget,
            # Text-widget position is its lower-left corner. Starting it at
            # the horizontal midpoint while also giving it full width shifts
            # every popup heading right by half a menu. Keep the full-width
            # widget anchored to the inner left edge and center its text.
            position=(15.0, self._height - 24.0),
            size=(self._width - 30.0, 22.0),
            text=heading, scale=0.66, maxwidth=self._width - 38.0,
            color=(0.99, 0.94, 0.90),
            h_align='center', v_align='center', shadow=0.35, flatness=0.85)
        bui.imagewidget(
            parent=self.root_widget,
            position=(14.0, self._height - self._header_h - 1.0),
            size=(self._width - 28.0, 1.0),
            texture=bui.gettexture('white'), color=edge, opacity=0.65)

        body_y = 9.0
        body_h = max(36.0, self._height - self._header_h - 15.0)
        if self._use_scroll:
            self._scrollwidget = bui.scrollwidget(
                parent=self.root_widget, position=(12.0, body_y),
                size=(self._width - 24.0, body_h),
                color=bg, border_opacity=0.0)
            self._columnwidget = bui.columnwidget(
                parent=self._scrollwidget, border=0, margin=0)
        else:
            self._offset_widget = bui.containerwidget(
                parent=self.root_widget, position=(12.0, body_y),
                size=(self._width - 24.0, body_h),
                background=False)
            self._columnwidget = bui.columnwidget(
                parent=self._offset_widget, border=0, margin=0)

        self._choice_widgets = {}
        buttons = []
        popup_ref = weakref.ref(self)
        for choice, label in zip(self._choices, self._display):
            selected = choice == current_choice

            # The callback holds only a weak ref; the old lambda captured
            # self and caused _EPWPopupMenuWindow to outlive its widget.
            def _activate_choice(c=choice, pref=popup_ref):
                popup = pref()
                if popup is not None:
                    popup._activate_choice(c)

            _rw = self._width - 42.0
            btn = bui.containerwidget(
                parent=self._columnwidget, size=(_rw, 34.0),
                background=False)
            _fx_button(
                btn, 0.0, 2.0, _rw, 30.0, label,
                (0.1, 0.68, 0.3) if selected
                else _palette(_UI_COLOR[0])['accent'],
                _activate_choice, scale=0.68)
            self._choice_widgets[choice] = btn
            buttons.append(btn)

        if buttons:
            try:
                bui.containerwidget(edit=self._columnwidget,
                                    selected_child=buttons[0],
                                    visible_child=buttons[0])
            except Exception:
                pass
            bui.containerwidget(
                edit=self.root_widget, on_cancel_call=self.on_popup_cancel)

    def _getdelegate(self):
        return None if self._delegate is None else self._delegate()

    def _finish(self) -> None:
        if self._transitioning_out:
            return
        self._transitioning_out = True
        delegate = self._getdelegate()
        if delegate is not None:
            try:
                delegate.popup_menu_closing(self)
            except Exception:
                pass
        try:
            bui.containerwidget(edit=self.root_widget, transition='out_scale')
        except Exception:
            pass

    def _activate_choice(self, choice: str) -> None:
        if self._transitioning_out:
            return
        self._current_choice = choice
        try:
            bui.getsound('click01').play()
        except Exception:
            pass
        delegate = self._getdelegate()
        self._finish()
        if delegate is not None:
            try:
                delegate.popup_menu_selected_choice(self, choice)
            except Exception:
                _print_exception('custom popup selection failed')

    def get_choice_widget(self, choice: str):
        return self._choice_widgets.get(choice)

    def on_popup_cancel(self) -> None:
        if not self._transitioning_out:
            try:
                bui.getsound('swish').play()
            except Exception:
                pass
        self._finish()


def _rounded_rim(w: float, h: float, radius: float, inset: float,
                 spacing: float = 18.0) -> List[Tuple[float, float]]:
    rr = max(2.0, radius - inset)
    x0, x1, y0, y1 = inset, w - inset, inset, h - inset
    lh = (x1 - x0) - 2 * rr
    lv = (y1 - y0) - 2 * rr
    arc = math.pi * rr / 2
    total = 2 * lh + 2 * lv + 4 * arc
    n = max(24, int(round(total / spacing)))
    pts = []
    for k in range(n):
        d = total * k / n
        if d < lh:
            p = (x0 + rr + d, y0)
        else:
            d -= lh
            if d < arc:
                a = -math.pi / 2 + d / rr
                p = (x1 - rr + rr * math.cos(a), y0 + rr + rr * math.sin(a))
            else:
                d -= arc
                if d < lv:
                    p = (x1, y0 + rr + d)
                else:
                    d -= lv
                    if d < arc:
                        a = d / rr
                        p = (x1 - rr + rr * math.cos(a), y1 - rr + rr * math.sin(a))
                    else:
                        d -= arc
                        if d < lh:
                            p = (x1 - rr - d, y1)
                        else:
                            d -= lh
                            if d < arc:
                                a = math.pi / 2 + d / rr
                                p = (x0 + rr + rr * math.cos(a),
                                     y1 - rr + rr * math.sin(a))
                            else:
                                d -= arc
                                if d < lv:
                                    p = (x0, y1 - rr - d)
                                else:
                                    d -= lv
                                    a = math.pi + d / rr
                                    p = (x0 + rr + rr * math.cos(a),
                                         y0 + rr + rr * math.sin(a))
        pts.append((p[0] / w, p[1] / h))
    return pts


class _Skin:

    def __init__(self, root: bui.Widget, w: float, h: float,
                 theme: Dict[str, Any], level: int,
                 cards: List[Tuple[float, float, float, float, float, str]],
                 halos: Optional[List[Any]] = None,
                 radius: float = 18.0,
                 texture_card_index: Optional[int] = None) -> None:
        self._items: List[Tuple[_Card, str]] = []
        self._items.append(
            (_Card(root, 0, 0, w, h, radius, bw=2.0, kind='body',
                   use_texture=False), 'body'))
        for i, (x, y, cw, ch, r, kind) in enumerate(cards):
            use_texture = (texture_card_index is not None
                           and i == texture_card_index)
            self._items.append((_Card(root, x, y, cw, ch, r, kind=kind,
                                      use_texture=use_texture), kind))
        self.fx = _FXLayer(root, w, h, level, theme, halos,
                           rim=_rounded_rim(w, h, radius, 5.0))
        self.pal: Dict[str, Any] = _palette(theme['a'])
        self.recolor(theme['a'])

    def recolor(self, rgb) -> None:
        pal = _palette(rgb)
        self.pal = pal
        kinds = _kind_colors(pal)
        textured = _texture_mode_active()
        for card, kind in self._items:
            fill, edge = kinds[kind]
            if textured:
                # Keep non-textured sections neutral; the one selected image
                # gets a white backing so transparent/white pixels stay clean.
                edge = (0.44, 0.37, 0.35)
                fill = (1.0, 1.0, 1.0) if card.tex is not None else (0.16, 0.14, 0.14)
            card.recolor(edge, fill, (1.0, 1.0, 1.0) if textured else pal['tex'])


_CFG_RECONNECT = 'BetterParty_Reconnect'
_CFG_ALERTS = 'BetterParty_Alerts'
_CFG_QUICK = 'BetterParty_Quick'
_CFG_CMDS = 'BetterParty_Cmds'
_CFG_AUTO_SEND = 'BetterParty_AutoSend'
_DEFAULT_QUICK = ['gg', 'nice one', 'lol', 'wait for me', 'brb', 'ez']
_DEFAULT_CMDS = ['/list', '/help', '/ping', '/stats']


class _Live:

    def __init__(self) -> None:
        self.connected = False
        self.session_start: Optional[float] = None
        self.addr = ''
        self.port = 0
        self.name = ''
        self.target: Optional[Tuple[str, int]] = None
        self.ping_ms: Optional[float] = None
        self.ping_hist: deque = deque(maxlen=24)
        self.user_left = False
        self.reconnect_at: Optional[float] = None
        self.reconnect_tries = 0


_L = _Live()
_tracker_timer: Any = None
_orig_disconnect: Any = globals().get('_orig_disconnect')


def _tracker_tick() -> None:
    try:
        info = bs.get_connection_to_host_info_2()
    except Exception:
        info = None
    now = time.time()
    cfg = babase.app.config
    try:
        if info is not None:
            addr = (getattr(info, 'address', '') or '')
            port = int(getattr(info, 'port', 0) or 0)
            name = (getattr(info, 'name', '') or '').strip()
            if not _L.connected:
                _L.connected = True
                _L.session_start = now
                _L.user_left = False
                _L.reconnect_at = None
                _L.reconnect_tries = 0
                _L.ping_hist.clear()
                if addr and port:
                    history_record(addr, port, name or None, joined=True)
            _L.addr, _L.port, _L.name = addr, port, name
            if addr and port:
                _L.target = (addr, port)
                e = _hist().get(_srv_key(addr, port))
                if name and isinstance(e, dict) and e.get('name') != name:
                    e['name'] = name
                    cfg.commit()
            return
        if _L.connected:
            _L.connected = False
            _L.session_start = None
            _L.ping_ms = None
            if cfg.get(_CFG_RECONNECT, False) and not _L.user_left and _L.target:
                _L.reconnect_tries = 0
                _L.reconnect_at = now + 5.0
                bui.screenmessage(_T('disc_reconnect'),
                                  color=(1, 0.8, 0.3))
            _L.user_left = False
        if _L.reconnect_at is not None and now >= _L.reconnect_at:
            if not cfg.get(_CFG_RECONNECT, False) or _L.target is None:
                _L.reconnect_at = None
                return
            _L.reconnect_tries += 1
            if _L.reconnect_tries > 3:
                _L.reconnect_at = None
                bui.screenmessage(_T('reconnect_gave_up'), color=(1, 0.4, 0.4))
                return
            bui.screenmessage(_T('reconnecting', n=_L.reconnect_tries),
                              color=(0.5, 1, 0.7))
            _L.reconnect_at = now + 10.0
            join_server(_L.target[0], _L.target[1])
    except Exception:
        _print_exception('tracker tick failed')


def _ping_monitor() -> None:
    while True:
        try:
            t = _L.target
            if t is not None and _L.connected:
                ms = _ping_once(t[0], t[1], tries=2, timeout=0.8)
                _L.ping_ms = ms
                _L.ping_hist.append(ms if ms is not None else 999.0)
            time.sleep(1.2)
        except Exception:
            time.sleep(2.0)


def _migrate_history() -> None:
    cfg = babase.app.config
    try:
        if _CFG_HISTORY in cfg:
            return
        for key in list(cfg.keys()):
            val = cfg.get(key)
            if (key != _CFG_HISTORY and str(key).endswith('_ServerHistory')
                    and isinstance(val, dict) and val
                    and all(isinstance(e, dict) and 'addr' in e and 'port' in e
                            for e in val.values())):
                cfg[_CFG_HISTORY] = val
                cfg.commit()
                return
    except Exception:
        pass


def _install_hooks() -> None:
    global _orig_disconnect, _tracker_timer
    if _orig_disconnect is None:
        _orig_disconnect = bs.disconnect_from_host
        orig_disconnect = _orig_disconnect

        def _wrapped(*args, **kwargs):
            _L.user_left = True
            _L.reconnect_at = None
            return orig_disconnect(*args, **kwargs)

        bs.disconnect_from_host = _wrapped
        threading.Thread(target=_ping_monitor, daemon=True).start()
    _tracker_timer = babase.AppTimer(1.0, _tracker_tick, repeat=True)


def join_server(addr, port) -> None:
    addr = str(addr).strip()
    port = int(port)

    def _go(ip: str) -> None:
        try:
            if bs.get_connection_to_host_info_2() is not None:
                _L.user_left = True
                bs.disconnect_from_host()
        except Exception:
            pass
        bs.connect_to_party(ip, port=port)

    if _is_ip_literal(addr):
        _go(addr)
        return

    def _work() -> None:
        try:
            res = socket.getaddrinfo(addr, port, 0, socket.SOCK_DGRAM)[0][4][0]
        except Exception:
            res = None

        def _done() -> None:
            if res is None:
                bui.screenmessage(
                    babase.Lstr(resource='internal.unableToResolveHostText'),
                    color=(1, 0, 0))
                bui.getsound('error').play()
            else:
                _go(res)
        bui.pushcall(_done, from_other_thread=True)
    threading.Thread(target=_work, daemon=True).start()


_UI_COLOR: List[Any] = [(0.16, 0.38, 0.92)]
_DISCORD_URL = 'https://discord.gg/V8KnB54fUF'
_CREDITS_BODY = (
    "As you can see, here we are, in a newer and a better version of "
    "PartyWindow. Let's just say it's the same as the regular one, but it "
    "looks way better, it has a lot of features and stuff, go check them out!")
_CREDITS_BY = 'Made by Nizar & Drap'


def _row_left(sx: float, sc: float, pad: float = 5.0) -> float:
    return -(sx * (1.0 - sc) / 2.0 + 9.0 - pad)


def _row_size(shift: float, sc: float) -> float:
    return 2.0 * shift / (1.0 - sc)


def _join_color(rgb):
    h, s, _v = colorsys.rgb_to_hsv(*rgb)
    return _hsv(h, 0.35 + s * 0.7, 1.0)


def _danger_color(rgb):
    h, s, _v = colorsys.rgb_to_hsv(*rgb)
    return _hsv(h, 0.3 + s * 0.5, 0.58)


def _dim(color, k: float = 0.5):
    return tuple(c * k for c in color[:3])


def _open_discord() -> None:
    try:
        bui.open_url(_DISCORD_URL)
        bui.screenmessage(_T('opening_discord'), color=(0.55, 0.62, 1.0))
    except Exception:
        try:
            if bui.clipboard_is_supported():
                bui.clipboard_set_text(_DISCORD_URL)
        except Exception:
            pass
        bui.screenmessage(_T('discord_copied'), color=(0.55, 0.62, 1.0))


def _onoff(v: Any) -> str:
    return _T('on' if v else 'off')


_SETTINGS_BACKUP_FORMAT = 'epw-settings'
_SETTINGS_BACKUP_VERSION = 1
_MAX_SETTINGS_BACKUP_CHARS = 65536
_BACKUP_SETTING_KEYS = (
    _CFG_THEME, _CFG_WINTER_MENU, _CFG_LEGACY_HOLIDAY_MENU,
    _CFG_FX, _CFG_SPEED, _CFG_HUB_TAB,
    _CFG_HUB_SORT, _CFG_AUTO,
    _CFG_MENU_SNOW,
    _CFG_SAVED_MSGS, _CFG_MUTED_PLAYERS, _CFG_TRANS_LANG, _CFG_LANG, _CFG_TEXTURE,
    _CFG_TEXTURE_NAME, _CFG_RECONNECT, _CFG_ALERTS, _CFG_QUICK, _CFG_CMDS,
    _CFG_AUTO_SEND, _CFG_TRANS_SRC_O, _CFG_TRANS_TGT_O, _CFG_TRANS_SRC_Y,
    _CFG_TRANS_TGT_Y, 'BetterParty_AutoGreet', 'PartyWindow_Wave_Colors')
_BACKUP_BOOL_KEYS = {
    _CFG_WINTER_MENU, _CFG_LEGACY_HOLIDAY_MENU,
    _CFG_AUTO, _CFG_MENU_SNOW, _CFG_RECONNECT,
    _CFG_ALERTS, _CFG_AUTO_SEND,
    'BetterParty_AutoGreet'}
_BACKUP_LIST_LIMITS = {
    _CFG_SAVED_MSGS: _MAX_SAVED_MSGS,
    _CFG_QUICK: 200,
    _CFG_CMDS: 200,
}
_BACKUP_STRING_KEYS = {
    _CFG_THEME, _CFG_HUB_TAB, _CFG_HUB_SORT, _CFG_TRANS_LANG, _CFG_LANG,
    _CFG_TEXTURE, _CFG_TEXTURE_NAME, _CFG_TRANS_SRC_O, _CFG_TRANS_TGT_O,
    _CFG_TRANS_SRC_Y, _CFG_TRANS_TGT_Y,
}


def _local_muted_players() -> List[Dict[str, str]]:
    records = babase.app.config.get(_CFG_MUTED_PLAYERS, [])
    if not isinstance(records, list):
        return []
    return [
        {'account': item['account'], 'name': item['name']}
        for item in records
        if (isinstance(item, dict)
            and set(item) == {'account', 'name'}
            and isinstance(item['account'], str) and item['account']
            and len(item['account']) <= 255
            and isinstance(item['name'], str) and len(item['name']) <= 120)
    ][-_MAX_MUTED_PLAYERS:]


def _set_local_player_muted(account: str, name: str, muted: bool) -> None:
    if not account or len(account) > 255:
        raise ValueError('A valid player account ID is required')
    cfg = babase.app.config
    records = _local_muted_players()
    records = [item for item in records if item['account'] != account]
    if muted:
        records.append({'account': account, 'name': name[:120]})
    cfg[_CFG_MUTED_PLAYERS] = records[-_MAX_MUTED_PLAYERS:]
    cfg.commit()


def _chat_message_sender(message: str) -> str:
    return message.split(':', 1)[0].strip() if ':' in message else ''


def _saved_message_sender(message: str) -> str:
    return message.split(' • ', 1)[0].strip() if ' • ' in message else ''


def _chat_player_names(recent: List[str], saved: List[str],
                       roster_names: Optional[List[str]] = None) -> List[str]:
    names = {}
    for messages, sender_for in (
            (recent, _chat_message_sender),
            (saved, _saved_message_sender)):
        if not isinstance(messages, list):
            continue
        for raw in reversed(messages):
            if isinstance(raw, str):
                name = sender_for(raw).strip()
                if name:
                    names.setdefault(name.casefold(), name)
    for name in roster_names or []:
        if isinstance(name, str) and name.strip():
            clean_name = name.strip()
            names.setdefault(clean_name.casefold(), clean_name)
    return sorted(names.values(), key=lambda name: name.casefold())


def _is_local_mute_match(sender: str, account: str,
                         records: List[Dict[str, str]]) -> bool:
    if account:
        return any(item['account'] == account for item in records)
    sender_key = sender.strip().casefold()
    return bool(sender_key) and any(
        item['name'].strip().casefold() == sender_key for item in records)


def _search_chat_entries(recent: List[str], saved: List[str],
                         query: str, player_filter: str
                         ) -> List[Tuple[str, str, str]]:
    query = query.strip().casefold()
    player_filter = player_filter.strip().casefold()
    matches = []
    for source, messages in (('recent', recent), ('saved', saved)):
        if not isinstance(messages, list):
            continue
        for raw in reversed(messages):
            if not isinstance(raw, str):
                continue
            sender = (_chat_message_sender(raw) if source == 'recent'
                      else _saved_message_sender(raw))
            if (query in raw.casefold()
                    and (not player_filter
                         or player_filter == sender.casefold())):
                matches.append((source, raw, sender))
    return matches


def _chat_search_layout(width: float, compact: bool):
    if compact:
        return (
            ((22, 256, width - 44, 34),
             (22, 216, width - 44, 34),
             (22, 176, width - 44, 34)),
            (30, 154, width - 60, 18),
            (22, 18, width - 44, 122),
        )
    return (
        ((22, 240, 142, 38),
         (178, 240, 122, 38),
         (314, 240, 224, 38)),
        (30, 222, width - 60, 18),
        (22, 18, width - 44, 190),
    )


def _chat_search_result_display(label: str, message: str
                                ) -> Tuple[str, float]:
    text = f'[{label}] {message}'
    lines = textwrap.wrap(
        text, width=68, break_long_words=True, break_on_hyphens=True)
    return '\n'.join(lines), max(34.0, 20.0 * len(lines))


def _validate_settings_backup(payload: Any
                              ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    if (not isinstance(payload, dict)
            or set(payload) != {'format', 'version', 'settings', 'favorites'}
            or payload.get('format') != _SETTINGS_BACKUP_FORMAT
            or type(payload.get('version')) is not int
            or payload['version'] != _SETTINGS_BACKUP_VERSION):
        raise ValueError('Unsupported EPW backup format')

    settings = payload['settings']
    if not isinstance(settings, dict):
        raise ValueError('Invalid settings data')
    if not set(settings).issubset(_BACKUP_SETTING_KEYS):
        raise ValueError('Backup contains unsupported settings')

    for key, value in settings.items():
        if key in _BACKUP_BOOL_KEYS:
            if type(value) is not bool:
                raise ValueError('Invalid boolean setting')
        elif key in _BACKUP_LIST_LIMITS:
            limit = _BACKUP_LIST_LIMITS[key]
            if (not isinstance(value, list) or len(value) > limit
                    or any(not isinstance(item, str) or len(item) > 4000
                           for item in value)):
                raise ValueError('Invalid list setting')
        elif key == _CFG_MUTED_PLAYERS:
            if (not isinstance(value, list) or len(value) > _MAX_MUTED_PLAYERS
                    or any(not isinstance(item, dict)
                           or set(item) != {'account', 'name'}
                           or not isinstance(item['account'], str)
                           or not item['account'] or len(item['account']) > 255
                           or not isinstance(item['name'], str)
                           or len(item['name']) > 120 for item in value)):
                raise ValueError('Invalid muted players setting')
        elif key == _CFG_FX:
            if type(value) is not int or value not in (0, 1, 2):
                raise ValueError('Invalid effects setting')
        elif key == _CFG_SPEED:
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or value not in _SPEED_VALUES):
                raise ValueError('Invalid animation speed')
        elif key == 'PartyWindow_Wave_Colors':
            if (not isinstance(value, list) or len(value) != 2
                    or any(not isinstance(color, list) or len(color) != 3
                           or any(isinstance(c, bool)
                                  or not isinstance(c, (int, float))
                                  or not 0.0 <= c <= 1.0 for c in color)
                           for color in value)):
                raise ValueError('Invalid custom colors')
        elif key in _BACKUP_STRING_KEYS:
            if not isinstance(value, str) or len(value) > 80:
                raise ValueError('Invalid text setting')
            if (key == _CFG_THEME
                    and value not in set(THEMES) | {'Custom', 'Holiday'}):
                raise ValueError('Unknown theme')
            if key == _CFG_HUB_TAB and value not in ('history', 'favorites'):
                raise ValueError('Unknown server tab')
            if key == _CFG_HUB_SORT and value not in _HUB_SORTS:
                raise ValueError('Unknown server sort')
            if key == _CFG_LANG and value not in _LANG_IN:
                raise ValueError('Unknown interface language')
            if key in (_CFG_TRANS_SRC_O, _CFG_TRANS_TGT_O,
                       _CFG_TRANS_SRC_Y, _CFG_TRANS_TGT_Y):
                if value not in _TRANS_LANGS:
                    raise ValueError('Unknown translation language')
            if key == _CFG_TRANS_LANG:
                if value not in set(_TRANS_LANGS) | set(_TRANS_LANGS.values()):
                    raise ValueError('Unknown translation language')
            if key == _CFG_TEXTURE and value not in _TEX_NAMES + ['Custom']:
                raise ValueError('Unknown texture')
            if key == _CFG_TEXTURE_NAME and len(value) > 80:
                raise ValueError('Texture name is too long')
        else:
            raise ValueError('Unsupported setting')

    favorites = payload['favorites']
    if not isinstance(favorites, list) or len(favorites) > 300:
        raise ValueError('Invalid favorites data')
    normalized_favorites = []
    for favorite in favorites:
        if (not isinstance(favorite, dict)
                or set(favorite) != {'addr', 'port', 'name'}):
            raise ValueError('Invalid favorite')
        addr, port, name = (favorite['addr'], favorite['port'],
                            favorite['name'])
        if (not isinstance(addr, str) or not addr or len(addr) > 255
                or addr != addr.strip()
                or any(char.isspace() for char in addr)
                or type(port) is not int or not 1 <= port <= 65535
                or not isinstance(name, str) or len(name) > 120):
            raise ValueError('Invalid favorite')
        normalized_favorites.append({
            'addr': addr, 'port': port, 'name': name or addr})
    settings = dict(settings)
    if settings.get(_CFG_THEME) == 'Holiday':
        settings[_CFG_THEME] = 'Winter'
    legacy_menu_value = settings.pop(_CFG_LEGACY_HOLIDAY_MENU, None)
    if _CFG_WINTER_MENU not in settings and legacy_menu_value is not None:
        settings[_CFG_WINTER_MENU] = legacy_menu_value
    return settings, normalized_favorites


def _settings_backup_json() -> str:
    cfg = babase.app.config
    settings = {
        key: cfg[key] for key in _BACKUP_SETTING_KEYS
        if key in cfg and key != _CFG_LEGACY_HOLIDAY_MENU}
    if (_CFG_WINTER_MENU not in settings
            and _CFG_LEGACY_HOLIDAY_MENU in cfg):
        settings[_CFG_WINTER_MENU] = bool(
            cfg.get(_CFG_LEGACY_HOLIDAY_MENU, True))
    if settings.get(_CFG_THEME) == 'Holiday':
        settings[_CFG_THEME] = 'Winter'
    favorites = []
    saved = cfg.get('Saved Servers', {})
    if isinstance(saved, dict):
        for key, value in saved.items():
            if not isinstance(value, dict):
                continue
            try:
                addr = str(value.get('addr', '')).strip()
                port = int(value.get('port', 0))
                name = str(value.get('name', '') or addr)
            except (TypeError, ValueError):
                continue
            if key == _srv_key(addr, port) and addr:
                favorites.append({'addr': addr, 'port': port, 'name': name})
    payload = {
        'format': _SETTINGS_BACKUP_FORMAT,
        'version': _SETTINGS_BACKUP_VERSION,
        'settings': settings,
        'favorites': favorites,
    }
    _validate_settings_backup(payload)
    text = json.dumps(payload, ensure_ascii=False, separators=(',', ':'))
    if len(text) > _MAX_SETTINGS_BACKUP_CHARS:
        raise ValueError('EPW backup is too large')
    return text


def _parse_settings_backup(raw: str
                           ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError('Empty EPW backup')
    if len(raw) > _MAX_SETTINGS_BACKUP_CHARS:
        raise ValueError('EPW backup is too large')
    try:
        payload = json.loads(raw)
    except (TypeError, RecursionError, json.JSONDecodeError) as exc:
        raise ValueError('Invalid EPW backup JSON') from exc
    return _validate_settings_backup(payload)


def _apply_settings_backup(settings: Dict[str, Any],
                           favorites: List[Dict[str, Any]]) -> None:
    cfg = babase.app.config
    for key, value in settings.items():
        cfg[key] = value

    saved = cfg.get('Saved Servers', {})
    if not isinstance(saved, dict):
        saved = {}
    for key, value in list(saved.items()):
        if not isinstance(value, dict):
            continue
        try:
            addr = str(value.get('addr', '')).strip()
            port = int(value.get('port', 0))
        except (TypeError, ValueError):
            continue
        if addr and key == _srv_key(addr, port):
            del saved[key]
    for favorite in favorites:
        key = _srv_key(favorite['addr'], favorite['port'])
        saved[key] = dict(favorite)
    cfg['Saved Servers'] = saved
    cfg.commit()
    if _CFG_THEME in settings:
        _save_theme_preference(settings[_CFG_THEME])


def _options_items() -> Tuple[List[str], List[str]]:
    cfg = babase.app.config
    muted = cfg.resolve('Chat Muted')
    rc = cfg.get(_CFG_RECONNECT, False)
    al = cfg.get(_CFG_ALERTS, True)
    auto_send = bool(cfg.get(_CFG_AUTO_SEND, True))
    menu_snow = bool(cfg.get(_CFG_MENU_SNOW, True))
    try:
        ag = _fr_auto_greet_enabled()
    except Exception:
        ag = True
    tgt_o = cfg.get(_CFG_TRANS_TGT_O, 'English')
    tgt_y = cfg.get(_CFG_TRANS_TGT_Y, 'English')
    return (['profile', 'mute', 'clear', 'autosend', 'reconnect', 'alerts',
             'autogreet', 'menu_snow', 'copyip', 'trans_settings', 'language', 'backup',
             'chat_search', 'muted_players', 'credits'],
            [_T('menu_profile'),
             _T('menu_unmute') if muted else _T('menu_mute'),
             _T('menu_clear'),
             _T('menu_autosend', s=_onoff(auto_send)),
             _T('menu_reconnect', s=_onoff(rc)),
             _T('menu_alerts', s=_onoff(al)),
             _T('menu_greet', s=_onoff(ag)),
             _T('menu_snow', s=_onoff(menu_snow)),
             _T('menu_copyip'),
             _T('menu_trans'),
             _T('menu_lang'),
             _T('menu_backup'),
             _T('menu_chat_search'),
             _T('menu_muted_players'),
             _T('menu_credits')])


def _options_choice(choice: str, party: Any = None) -> None:
    cfg = babase.app.config
    if choice == 'profile':
        try:
            _fr_open_profile(None)
        except Exception:
            _print_exception('profile failed')
        return
    if choice == 'mute':
        cfg['Chat Muted'] = not bool(cfg.resolve('Chat Muted'))
        cfg.apply_and_commit()
    elif choice == 'clear':
        if party is not None:
            party._clear_chat()
    elif choice == 'chat_search':
        if party is not None:
            _ChatSearchWindow(party)
    elif choice == 'muted_players':
        _MutedPlayersWindow(party)
    elif choice == 'autosend':
        enabled = not bool(cfg.get(_CFG_AUTO_SEND, True))
        cfg[_CFG_AUTO_SEND] = enabled
        cfg.commit()
        if party is not None:
            try:
                party._configure_auto_send()
            except Exception:
                _print_exception('Auto Send setting update failed')
        bui.screenmessage(
            _T('menu_autosend', s=_onoff(enabled)),
            color=(0.75, 1.0, 0.8) if enabled else (0.9, 0.85, 0.8))
    elif choice == 'reconnect':
        cfg[_CFG_RECONNECT] = not cfg.get(_CFG_RECONNECT, False)
        cfg.commit()
        if not cfg[_CFG_RECONNECT]:
            _L.reconnect_at = None
        bui.screenmessage(
            _T('menu_reconnect', s=_onoff(cfg[_CFG_RECONNECT])),
            color=(0.8, 0.9, 1))
    elif choice == 'alerts':
        cfg[_CFG_ALERTS] = not cfg.get(_CFG_ALERTS, True)
        cfg.commit()
        bui.screenmessage(
            _T('menu_alerts', s=_onoff(cfg[_CFG_ALERTS])),
            color=(0.8, 0.9, 1))
    elif choice == 'autogreet':
        try:
            new_val = not _fr_auto_greet_enabled()
            cfg[_CFG_AUTO_GREET] = new_val
            cfg.commit()
            bui.screenmessage(
                _T('menu_greet', s=_onoff(new_val)),
                color=(0.8, 0.9, 1))
        except Exception:
            pass
    elif choice == 'menu_snow':
        enabled = not bool(cfg.get(_CFG_MENU_SNOW, True))
        cfg[_CFG_MENU_SNOW] = enabled
        cfg.commit()
        _epw_menu_snow_update(party)
        bui.screenmessage(
            _T('menu_snow', s=_onoff(enabled)),
            color=(0.8, 0.9, 1.0))
    elif choice == 'copyip':
        if _L.connected and _L.addr and bui.clipboard_is_supported():
            bui.clipboard_set_text(f'{_L.addr}:{_L.port}')
            bui.screenmessage(babase.Lstr(resource='copyConfirmText'),
                              color=(0, 1, 0))
        else:
            bui.screenmessage(_T('join_first'), color=(1, 1, 0))
            bui.getsound('error').play()
    elif choice == 'trans_settings':
        if party is not None:
            party._show_trans_settings()
    elif choice == 'language':
        _open_lang_picker(party)
    elif choice == 'backup':
        _SettingsBackupWindow(party)
    elif choice == 'credits':
        _open_credits()


class _Overlay:

    def __init__(self, w: float, h: float, cards: List[Any],
                 outside_close: bool = False,
                 use_texture: bool = False) -> None:
        del outside_close
        ui = bui.app.ui_v1.uiscale
        scale = (1.3 if ui is bui.UIScale.SMALL else
                 1.3 if ui is bui.UIScale.MEDIUM else 1.0)
        self._root = bui.containerwidget(
            size=(w, h), transition='in_scale',
            parent=bui.get_special_widget('overlay_stack'),
            on_outside_click_call=None,
            scale=scale, background=False)
        self._use_texture = bool(use_texture)
        self._cards: List[Tuple[_Card, str]] = [
            (_Card(self._root, 0, 0, w, h, 16, bw=2.0, kind='body',
                   use_texture=use_texture), 'body')]
        for x, y, cw, ch, r, kind in cards:
            self._cards.append(
                (_Card(self._root, x, y, cw, ch, r, kind=kind,
                       use_texture=use_texture), kind))
        self._pal = _palette(_UI_COLOR[0])
        # Store each button's palette mode so some controls can use the
        # quieter native UI treatment instead of the animated accent tint.
        self._btns: List[Tuple[bui.Widget, str]] = []
        self._texts: List[Tuple[bui.Widget, str]] = []
        self._paint()
        self._timer: Any = bui.AppTimer(
            0.25, bui.WeakCallStrict(self._tick), repeat=True)

    def _paint(self) -> None:
        kinds = _kind_colors(self._pal)
        textured = self._use_texture and _texture_mode_active()
        for card, kind in self._cards:
            fill, edge = kinds[kind]
            if textured:
                edge, fill = (0.46, 0.40, 0.38), (0.055, 0.05, 0.05)
            card.recolor(edge, fill, (1.0, 1.0, 1.0) if textured else self._pal['tex'])

    def button(self, **kw) -> bui.Widget:
        # All overlay actions share the same rounded, no-black-face rendering.
        style = kw.pop('_button_style', 'accent')
        if style == 'neutral':
            color = kw.pop('color', self._pal['card'])
            textcolor = kw.pop('textcolor', self._pal['light'])
        else:
            color = kw.pop('color', self._pal['accent'])
            textcolor = kw.pop('textcolor', self._pal['text'])
        kw.pop('button_type', None)
        kw.pop('autoselect', None)
        b = _make_surface_button(
            parent=self._root, position=kw.pop('position'),
            size=kw.pop('size'), label=kw.pop('label', ''),
            on_activate_call=kw.pop('on_activate_call', None),
            color=color, textcolor=textcolor,
            text_scale=kw.pop('text_scale', 0.82),
            icon=kw.pop('icon', None), iconscale=kw.pop('iconscale', 1.0),
            selectable=kw.pop('selectable', True),
            enable_sound=kw.pop('enable_sound', True))
        self._btns.append((b, style))
        return b

    def text(self, role: str, **kw) -> bui.Widget:
        t = bui.textwidget(parent=self._root, color=self._pal[role], **kw)
        self._texts.append((t, role))
        return t

    def _tick(self) -> None:
        try:
            if not self._root.exists():
                self._timer = None
                return
            self._pal = pal = _palette(_UI_COLOR[0])
            self._paint()
            for b, style in self._btns:
                if style == 'neutral':
                    _surface_button_edit(b, color=pal['card'],
                                         textcolor=pal['light'])
                else:
                    _surface_button_edit(b, color=pal['accent'],
                                         textcolor=pal['text'])
            for t, role in self._texts:
                bui.textwidget(edit=t, color=pal[role])
        except Exception:
            pass

    def close(self) -> None:
        try:
            if self._root and self._root.exists():
                bui.containerwidget(edit=self._root, transition='out_scale')
        except Exception:
            _print_exception('BetterParty overlay close transition failed')
            return
        fr_state = globals().get('_FR')
        if fr_state is not None and getattr(fr_state, 'inbox_window', None) is self:
            fr_state.inbox_window = None


class _SettingsBackupWindow(_Overlay):
    """Export and restore EPW settings using a private clipboard backup."""

    def __init__(self, party: Any = None) -> None:
        self._party_ref = weakref.ref(party) if party is not None else None
        w, h = 520.0, 360.0
        super().__init__(w, h, [
            (12, h - 58, w - 24, 46, 12, 'head'),
            (16, h - 126, w - 32, 54, 12, 'card'),
            (16, 86, w - 32, 116, 12, 'field'),
        ], use_texture=False)
        self.text('text', position=(w / 2, h - 35), size=(0, 0),
                  scale=0.95, text=_T('backup_title'),
                  h_align='center', v_align='center')
        self.button(position=(18, h - 54), size=(34, 34),
                    label=_special_char(bui.SpecialChar.CLOSE),
                    on_activate_call=self.close)
        self.text('light', position=(28, h - 118), size=(w - 56, 46),
                  scale=0.56, text=_T('backup_warning'),
                  maxwidth=w - 68, h_align='center', v_align='center')
        self.text('light', position=(30, 176), size=(w - 60, 16),
                  scale=0.52, text=_T('backup_input'),
                  h_align='left', v_align='center')
        self._field = bui.textwidget(
            parent=self._root, position=(30, 108), size=(w - 60, 62),
            editable=True, text='', max_chars=_MAX_SETTINGS_BACKUP_CHARS,
            description=_T('backup_input'), autoselect=True,
            h_align='left', v_align='center', shadow=0.3, flatness=1.0,
            color=(1.0, 1.0, 1.0))
        self.button(position=(22, 24), size=(148, 48),
                    label=_T('backup_copy'),
                    on_activate_call=self._copy_backup)
        self.button(position=(186, 24), size=(148, 48),
                    label=_T('backup_restore'),
                    on_activate_call=self._restore_backup)
        self.button(position=(350, 24), size=(148, 48),
                    label=babase.Lstr(resource='cancelText'),
                    on_activate_call=self.close,
                    _button_style='neutral')
        bui.containerwidget(
            edit=self._root, on_cancel_call=self.close,
            selected_child=self._field)

    def _copy_backup(self) -> None:
        try:
            payload = _settings_backup_json()
            bui.textwidget(edit=self._field, text=payload)
        except Exception:
            _print_exception('EPW settings backup export failed')
            bui.screenmessage(_T('backup_export_failed'),
                              color=(1.0, 0.45, 0.35))
            return
        try:
            if bui.clipboard_is_supported():
                bui.clipboard_set_text(payload)
                bui.screenmessage(_T('backup_copied'),
                                  color=(0.55, 0.9, 1.0))
                return
        except Exception:
            _print_exception('EPW settings backup clipboard copy failed')
        bui.screenmessage(_T('backup_manual'),
                          color=(1.0, 0.8, 0.35))

    def _restore_backup(self) -> None:
        raw = bui.textwidget(query=self._field) or ''
        try:
            settings, favorites = _parse_settings_backup(raw)
        except ValueError:
            bui.screenmessage(_T('backup_invalid'),
                              color=(1.0, 0.45, 0.35))
            bui.getsound('error').play()
            return
        ConfirmWindow(
            babase.Lstr(value=_T('backup_confirm')),
            bui.CallStrict(self._apply_backup, settings, favorites),
            width=460, height=170)

    def _apply_backup(self, settings: Dict[str, Any],
                      favorites: List[Dict[str, Any]]) -> None:
        try:
            _apply_settings_backup(settings, favorites)
        except Exception:
            _print_exception('EPW settings backup restore failed')
            bui.screenmessage(_T('backup_failed'),
                              color=(1.0, 0.45, 0.35))
            return
        party = self._party_ref() if self._party_ref is not None else None
        if party is not None:
            try:
                party._reload_chat_messages()
            except Exception:
                _print_exception('EPW chat refresh after backup restore failed')
        self.close()
        bui.getsound('ding').play()
        bui.screenmessage(_T('backup_restored'),
                          color=(0.55, 0.9, 1.0))


def _fx_button(parent: Any, x: float, y: float, w: float, h: float,
               label: str, color, call: Any, scale: float = 0.78
               ) -> Tuple[Any, Any, Any]:
    """Flat rounded 'Invite style' button: soft corners + gloss strip, with
    the real (invisible) button on top.  Returns (rrect, text, btn)."""
    rr = _RRect(parent, x, y, w, h, 9, color=tuple(color))
    bui.imagewidget(parent=parent, position=(x + 7, y + h / 2),
                    size=(w - 14, h / 2 - 2), texture=bui.gettexture('white'),
                    color=(1, 1, 1), opacity=0.2)
    lum = 0.3 * color[0] + 0.59 * color[1] + 0.11 * color[2]
    tc = (1, 1, 1) if lum < 0.62 else (0.08, 0.08, 0.1)
    sw, sh = (w - 16) / scale, h / scale
    txt = bui.textwidget(
        parent=parent, position=(x + w / 2 - sw / 2, y + h / 2 - sh / 2),
        size=(sw, sh), scale=scale, h_align='center', v_align='center',
        text=label, color=tc, shadow=0.35, maxwidth=sw)
    btn = bui.buttonwidget(
        parent=parent, position=(x, y), size=(w, h), label='',
        button_type='square', texture=bui.gettexture('white'),
        color=(1, 1, 1), opacity=0.0, autoselect=True, on_activate_call=call)
    return rr, txt, btn


def _fx_btn_recolor(item: Tuple[Any, Any], color) -> None:
    rr, txt = item
    rr.recolor(tuple(color))
    lum = 0.3 * color[0] + 0.59 * color[1] + 0.11 * color[2]
    bui.textwidget(edit=txt, color=(1, 1, 1) if lum < 0.62
                   else (0.08, 0.08, 0.1))


class _ChatSearchWindow(_Overlay):
    """Search the game's current chat buffer and explicitly saved messages."""

    def __init__(self, party: Any) -> None:
        self._party_ref = weakref.ref(party)
        self._selected_player = ''
        self._player_popup = None
        self._player_choice_names: Dict[str, str] = {}
        self._popup_type = 'chat_search'
        w, h = 560.0, 500.0
        super().__init__(w, h, [
            (12, h - 58, w - 24, 46, 12, 'head'),
            (16, h - 205, w - 32, 145, 12, 'field'),
            (16, 14, w - 32, 270, 12, 'card'),
        ])
        self.text('text', position=(w / 2, h - 35), size=(0, 0),
                  scale=0.95, text=_T('chat_search_title'),
                  h_align='center', v_align='center')
        self.button(position=(18, h - 54), size=(34, 34),
                    label=_special_char(bui.SpecialChar.CLOSE),
                    on_activate_call=self.close)
        self.text('light', position=(28, h - 79),
                  size=(w - 56, 32), scale=0.48,
                  text=_T('chat_search_hint'), maxwidth=w - 68,
                  h_align='center', v_align='center')
        self.text('light', position=(30, h - 103), size=(0, 16),
                  scale=0.5, text=_T('chat_search_text'),
                  h_align='left', v_align='center')
        self._query = bui.textwidget(
            parent=self._root, position=(30, h - 143),
            size=(w - 60, 30), editable=True, text='', max_chars=120,
            description=_T('chat_search_text'), autoselect=True,
            h_align='left', v_align='center', shadow=0.3, flatness=1.0,
            color=(1.0, 1.0, 1.0))
        self.text('light', position=(30, h - 158), size=(0, 16),
                  scale=0.5, text=_T('chat_search_player'),
                  h_align='left', v_align='center')
        self._player_button = self.button(
            position=(30, h - 198), size=(w - 60, 30),
            label=_T('chat_search_all_players'),
            on_activate_call=self._open_player_filter, text_scale=0.64)
        try:
            bui.textwidget(edit=self._query, on_submit_call=self._search)
        except TypeError:
            bui.textwidget(edit=self._query,
                           on_return_press_call=self._search)
        compact = bui.app.ui_v1.uiscale is bui.UIScale.SMALL
        actions, count_rect, scroll_rect = _chat_search_layout(w, compact)
        self.button(position=actions[0][:2], size=actions[0][2:],
                    label=_T('chat_search_go'),
                    on_activate_call=self._search)
        self.button(position=actions[1][:2], size=actions[1][2:],
                    label=_T('chat_search_clear'),
                    on_activate_call=self._clear)
        self.button(position=actions[2][:2], size=actions[2][2:],
                    label=_T('chat_search_mutes'),
                    on_activate_call=self._open_mutes,
                    _button_style='neutral')
        self._count = self.text(
            'light', position=count_rect[:2], size=count_rect[2:],
            scale=0.48, text='', h_align='center', v_align='center')
        self._scroll = bui.scrollwidget(
            parent=self._root, position=scroll_rect[:2],
            size=scroll_rect[2:],
            border_opacity=0.0, color=self._pal['accent'])
        self._col = bui.columnwidget(
            parent=self._scroll, border=0, margin=0)
        self._result_rows: List[bui.Widget] = []
        bui.containerwidget(edit=self._root, on_cancel_call=self.close,
                            selected_child=self._query)
        self._search()

    def _player_button_label(self) -> str:
        name = self._selected_player or _T('chat_search_all_players')
        return name if len(name) <= 48 else name[:45] + '...'

    def _open_player_filter(self) -> None:
        if self._player_popup is not None:
            return
        try:
            recent = list(bs.get_chat_messages() or [])
            saved_value = babase.app.config.get(_CFG_SAVED_MSGS, [])
            saved = saved_value if isinstance(saved_value, list) else []
            roster_names = []
            party = self._party_ref()
            if party is not None:
                for entry in party._roster or []:
                    if not isinstance(entry, dict):
                        continue
                    name = party._roster_name(entry).strip()
                    if name and name != '???':
                        roster_names.append(name)
                    for player in entry.get('players') or []:
                        if isinstance(player, dict):
                            roster_names.extend(
                                str(player.get(key) or '')
                                for key in ('name_full', 'name'))
            names = _chat_player_names(recent, saved, roster_names)
        except Exception:
            _print_exception('EPW player filter list failed')
            bui.screenmessage(_T('chat_search_failed'),
                              color=(1.0, 0.45, 0.35))
            return

        choices = ['all']
        display = [_T('chat_search_all_players')]
        self._player_choice_names = {'all': ''}
        for index, name in enumerate(names):
            choice = f'player_{index}'
            choices.append(choice)
            display.append(name)
            self._player_choice_names[choice] = name
        current = next(
            (choice for choice, name in self._player_choice_names.items()
             if name and name.casefold() == self._selected_player.casefold()),
            'all')
        self._player_popup = _EPWPopupMenuWindow(
            position=self._player_button.get_screen_space_center(),
            scale=_popup_scale(), choices=choices,
            choices_display=_creat_Lstr_list(display),
            current_choice=current, delegate=self)

    def popup_menu_closing(self, popup_window) -> None:
        if popup_window is self._player_popup:
            self._player_popup = None

    def popup_menu_selected_choice(self, popup_window, choice: str) -> None:
        del popup_window
        if choice not in self._player_choice_names:
            return
        self._selected_player = self._player_choice_names[choice]
        _surface_button_edit(
            self._player_button, label=self._player_button_label())
        self._search()

    def close(self) -> None:
        popup = self._player_popup
        if popup is not None:
            popup.on_popup_cancel()
        super().close()

    def _clear_results(self) -> None:
        while self._result_rows:
            self._result_rows.pop().delete()

    def _search(self) -> None:
        try:
            recent = list(bs.get_chat_messages() or [])
            saved_value = babase.app.config.get(_CFG_SAVED_MSGS, [])
            saved = saved_value if isinstance(saved_value, list) else []
            matches = _search_chat_entries(
                recent, saved,
                bui.textwidget(query=self._query) or '',
                self._selected_player)
        except Exception:
            _print_exception('EPW chat search failed')
            self._clear_results()
            bui.textwidget(edit=self._count, text=_T('chat_search_failed'))
            return

        party = self._party_ref()
        if party is not None:
            matches = [
                item for item in matches
                if not (party._is_locally_muted_message(item[1])
                        if item[0] == 'recent'
                        else party._is_locally_muted_sender(item[2]))
            ]
        self._clear_results()
        shown = matches[:100]
        bui.textwidget(
            edit=self._count,
            text=_T('chat_search_results', n=len(matches)))
        if not shown:
            row = bui.textwidget(
                parent=self._col, h_align='center', v_align='center',
                scale=0.55, size=(480, 38), text=_T('chat_search_none'),
                color=(0.7, 0.75, 0.82))
            self._result_rows.append(row)
            return
        for source, message, _sender in shown:
            label = (_T('chat_search_recent') if source == 'recent'
                     else _T('chat_search_saved'))
            display, row_height = _chat_search_result_display(label, message)
            row = bui.textwidget(
                parent=self._col, h_align='left', v_align='center',
                scale=0.52, size=(480, row_height),
                text=display, selectable=True,
                maxwidth=480 / 0.52, shadow=0.2, flatness=1.0,
                color=(0.88, 0.92, 1.0))
            self._result_rows.append(row)

    def _clear(self) -> None:
        bui.textwidget(edit=self._query, text='')
        self._selected_player = ''
        _surface_button_edit(
            self._player_button, label=self._player_button_label())
        self._search()

    def _open_mutes(self) -> None:
        party = self._party_ref()
        _MutedPlayersWindow(party)


class _MutedPlayersWindow(_Overlay):
    """Manage local chat filters by player account ID."""

    def __init__(self, party: Any = None) -> None:
        self._party_ref = weakref.ref(party) if party is not None else None
        self._row_widgets: List[bui.Widget] = []
        w, h = 460.0, 400.0
        super().__init__(w, h, [
            (12, h - 58, w - 24, 46, 12, 'head'),
            (14, 14, w - 28, h - 84, 12, 'card'),
        ])
        self.text('text', position=(w / 2, h - 35), size=(0, 0),
                  scale=0.95, text=_T('muted_title'),
                  h_align='center', v_align='center')
        close = self.button(
            position=(18, h - 54), size=(34, 34),
            label=_special_char(bui.SpecialChar.CLOSE),
            on_activate_call=self.close)
        self._scroll = bui.scrollwidget(
            parent=self._root, position=(22, 22), size=(w - 44, h - 98),
            border_opacity=0.0, color=self._pal['accent'])
        self._col = bui.columnwidget(
            parent=self._scroll, border=0, margin=0)
        bui.containerwidget(edit=self._root, on_cancel_call=self.close,
                            selected_child=close)
        self._refresh()

    def _refresh(self) -> None:
        while self._row_widgets:
            self._row_widgets.pop().delete()
        records = _local_muted_players()
        if not records:
            row = bui.textwidget(
                parent=self._col, h_align='center', v_align='center',
                scale=0.55, size=(400, 40), text=_T('muted_none'),
                color=(0.7, 0.75, 0.82))
            self._row_widgets.append(row)
            return
        for record in records:
            account, name = record['account'], record['name']
            row = bui.containerwidget(parent=self._col, size=(410, 42),
                                      background=False)
            self._row_widgets.append(row)
            bui.textwidget(
                parent=row, position=(8, 8), size=(228, 28),
                h_align='left', v_align='center', scale=0.58,
                text=name or account, maxwidth=220 / 0.58,
                color=(0.88, 0.92, 1.0))
            _fx_button(
                row, 240, 5, 162, 32,
                _T('muted_unmute', n=name or account),
                self._pal['accent'],
                bui.CallStrict(self._unmute, account, name), scale=0.6)

    def _unmute(self, account: str, name: str) -> None:
        try:
            _set_local_player_muted(account, name, False)
            party = self._party_ref() if self._party_ref is not None else None
            if party is not None:
                party._reload_chat_messages()
        except Exception:
            _print_exception('EPW local mute update failed')
            bui.screenmessage(_T('muted_failed'),
                              color=(1.0, 0.45, 0.35))
            return
        bui.screenmessage(_T('muted_removed', n=name or account),
                          color=(0.6, 1.0, 0.7))
        self._refresh()


class _OptionsMenu(_Overlay):
    """Styled replacement for the stock popup behind the settings button."""

    def __init__(self, party: Any) -> None:
        self._party_ref = weakref.ref(party)
        choices, display = _options_items()
        W = 340.0
        ROW, GAP = 40.0, 4.0
        view_h = min(len(choices) * ROW + 6, 316.0)
        H = view_h + 76
        super().__init__(W, H, [
            (12, H - 58, W - 24, 46, 12, 'head'),
            (12, 12, W - 24, view_h + 6, 12, 'card')])
        self.text('text', position=(W / 2, H - 35), size=(0, 0), scale=0.95,
                  text=_T('menu_title'), h_align='center', v_align='center')
        close = self.button(
            position=(18, H - 54), size=(34, 34),
            label=_special_char(bui.SpecialChar.CLOSE),
            on_activate_call=self.close)
        bui.containerwidget(
            edit=self._root, on_cancel_call=bui.WeakCallStrict(self.close),
            selected_child=close)
        scroll = bui.scrollwidget(
            parent=self._root, position=(16, 15), size=(W - 32, view_h),
            border_opacity=0.0, color=self._pal['accent'])
        col = bui.columnwidget(parent=scroll, border=0, margin=0)
        RW = W - 54
        self._fx_items: List[Tuple[Any, Any]] = []
        for ch, disp in zip(choices, display):
            c = bui.containerwidget(parent=col, size=(RW, ROW),
                                    background=False)
            rr, txt, _b = _fx_button(
                c, 0, 3, RW, ROW - 6, disp, self._pal['accent'],
                bui.CallStrict(self._pick, ch), scale=0.74)
            self._fx_items.append((rr, txt))

    def _tick(self) -> None:
        super()._tick()
        try:
            for it in self._fx_items:
                _fx_btn_recolor(it, self._pal['accent'])
        except Exception:
            pass

    def _pick(self, choice: str) -> None:
        party = self._party_ref()
        self.close()
        _options_choice(choice, party)
        if choice == 'mute' and party is not None:
            try:
                party._update()
            except Exception:
                pass


class _LangPicker(_Overlay):
    def __init__(self, party: Any) -> None:
        self._party_ref = weakref.ref(party) if party is not None else None
        W, ROW = 340.0, 44.0
        H = 76 + len(_LANGS) * (ROW + 6) + 12
        super().__init__(W, H, [
            (12, H - 58, W - 24, 46, 12, 'head'),
            (12, 12, W - 24, H - 58 - 18, 12, 'card')])
        self.text('text', position=(W / 2, H - 35), size=(0, 0), scale=0.95,
                  text=_T('lang_title'), h_align='center', v_align='center')
        close = self.button(
            position=(18, H - 54), size=(34, 34),
            label=_special_char(bui.SpecialChar.CLOSE),
            on_activate_call=self.close)
        bui.containerwidget(
            edit=self._root, on_cancel_call=bui.WeakCallStrict(self.close),
            selected_child=close)
        cur = _cur_lang()
        self._fx_items: List[Tuple[Any, Any]] = []
        self._fx_cur: List[bool] = []
        y = H - 58 - 18 - ROW
        for code, flag, native in _LANGS:
            is_cur = code == cur
            rr, txt, _b = _fx_button(
                self._root, 24, y + 2, W - 48, ROW - 4,
                _lang_menu_label(code, flag, native),
                (0.1, 0.68, 0.3) if is_cur else self._pal['accent'],
                bui.CallStrict(self._pick, code), scale=0.85)
            self._fx_items.append((rr, txt))
            self._fx_cur.append(is_cur)
            y -= ROW + 6

    def _tick(self) -> None:
        super()._tick()
        try:
            for it, is_cur in zip(self._fx_items, self._fx_cur):
                _fx_btn_recolor(it, (0.1, 0.68, 0.3) if is_cur
                                else self._pal['accent'])
        except Exception:
            pass

    def _pick(self, code: str) -> None:
        party = self._party_ref() if self._party_ref else None
        self.close()
        _apply_language(code, party)


def _open_lang_picker(party: Any) -> None:
    bui.getsound('swish').play()
    _LangPicker(party)


def _apply_language(code: str, party: Any) -> None:
    """Save the language and rebuild the party window so it takes effect."""
    cfg = babase.app.config
    if code not in _LANG_IN:
        return
    cfg[_CFG_LANG] = code
    cfg.commit()
    bui.screenmessage(_T('lang_set', n=_LANG_IN[code][code]),
                      color=(0.5, 1, 0.7))
    try:
        if party is not None:
            party.close()
        bui.apptimer(0.45, lambda: _party_window_factory())
    except Exception:
        _print_exception('BetterParty: language switch failed')


class _CreditsCard(_Overlay):
    def __init__(self) -> None:
        lines = textwrap.wrap(_CREDITS_BODY, 42)
        lh = 19.0
        W = 380.0
        content_h = 14 + len(lines) * lh + 14 + 28
        H = content_h + 128
        super().__init__(W, H, [
            (12, H - 58, W - 24, 46, 12, 'head'),
            (12, 62, W - 24, content_h, 12, 'card')])
        self.text('text', position=(W / 2, H - 35), size=(0, 0), scale=1.0,
                  text=_T('credits_title'), h_align='center', v_align='center')
        top = 62 + content_h
        for i, line in enumerate(lines):
            self.text('text', position=(W / 2, top - 14 - lh * (i + 0.5)),
                      size=(0, 0), scale=0.62, text=line, maxwidth=W - 40,
                      h_align='center', v_align='center')
        self.text('light', position=(W / 2, 62 + 20), size=(0, 0), scale=0.85,
                  text=_CREDITS_BY, maxwidth=W - 40, h_align='center',
                  v_align='center')
        exit_btn = self.button(
            position=(W / 2 - 150, 14), size=(140, 40), label=_T('exit'),
            on_activate_call=self.close)
        self.button(
            position=(W / 2 + 10, 14), size=(140, 40), label='Discord',
            icon=bui.gettexture('discordLogo'), iconscale=0.9,
            on_activate_call=_open_discord)
        bui.containerwidget(edit=self._root, on_cancel_call=self.close)


class _TextureNameDialog(_Overlay):
    """Accept a BombSquad texture asset identifier from the user."""

    def __init__(self, party: Any) -> None:
        self._party_ref = weakref.ref(party)
        w, h = 440.0, 240.0
        super().__init__(w, h, [
            (12, h - 58, w - 24, 46, 12, 'head'),
            (24, 88, w - 48, 46, 10, 'field'),
        ], use_texture=False)
        self.text('text', position=(w / 2, h - 35), size=(0, 0),
                  scale=1.0, text=_T('tex_title'),
                  h_align='center', v_align='center')
        self.text('light', position=(34, 151), size=(0, 0),
                  scale=0.68, text=_T('tex_label'),
                  h_align='left', v_align='center')
        self._field = bui.textwidget(
            parent=self._root, position=(34, 92), size=(w - 68, 38),
            editable=True, text=_tex_custom_name(), max_chars=80,
            maxwidth=w - 84, description=_T('tex_label'),
            autoselect=True, h_align='left', v_align='center',
            shadow=0.3, flatness=1.0, color=(1.0, 1.0, 1.0))
        # Draw the two action surfaces ourselves instead of using
        # buttonwidget here. On some mobile UI builds, the native button's
        # rectangular face renders almost black inside its rounded edge.
        # These rounded panels keep the whole button face in the same warm
        # palette as this dialog; the text widgets provide the actual input.
        # Keep these two hand-built action surfaces exactly as the proven
        # no-black-face version; the shared button implementation below now
        # brings the rest of the PartyWindow into the same style.
        button_specs = (
            (50.0, 18.0, 150.0, 50.0,
             (0.48, 0.27, 0.24), (0.31, 0.17, 0.16),
             babase.Lstr(resource='cancelText'), self.close),
            (240.0, 18.0, 150.0, 50.0,
             (0.20, 0.48, 0.34), (0.12, 0.34, 0.23),
             _T('tex_apply'), self._apply),
        )
        action_widgets = []
        for x, y, bw, bh, edge_col, face_col, label, callback in button_specs:
            _RRect(self._root, x, y, bw, bh, 12.0, color=edge_col)
            _RRect(self._root, x + 2.0, y + 2.0, bw - 4.0, bh - 4.0,
                   10.0, color=face_col)
            action = bui.textwidget(
                parent=self._root, position=(x + 4.0, y + 3.0),
                size=(bw - 8.0, bh - 6.0), text=label,
                scale=0.82, color=(0.98, 0.96, 0.94),
                h_align='center', v_align='center',
                click_activate=True, selectable=True,
                on_activate_call=callback)
            action_widgets.append(action)

        cancel, apply = action_widgets
        bui.widget(edit=cancel, right_widget=apply)
        bui.widget(edit=apply, left_widget=cancel)
        try:
            bui.textwidget(edit=self._field,
                           on_submit_call=self._apply,
                           on_return_press_call=self._apply)
        except Exception:
            pass
        # The action surfaces are selectable TextWidgets; they cannot be
        # supplied as native cancel_button/start_button handles.
        bui.containerwidget(
            edit=self._root, on_cancel_call=self.close,
            selected_child=self._field)

    def _apply(self) -> None:
        name = (bui.textwidget(query=self._field) or '').strip()
        if not name:
            bui.screenmessage(_T('tex_enter'),
                              color=(1.0, 0.45, 0.35))
            bui.getsound('error').play()
            return
        try:
            # Resolve now so an invalid identifier is not saved as the active one.
            bui.gettexture(name)
        except Exception:
            bui.screenmessage(_T('tex_notfound', n=name[:36]),
                              color=(1.0, 0.45, 0.35))
            bui.getsound('error').play()
            return
        cfg = babase.app.config
        cfg[_CFG_TEXTURE_NAME] = name
        cfg[_CFG_TEXTURE] = 'Custom'
        cfg.commit()
        _tex_refresh()
        party = self._party_ref()
        if party is not None:
            try:
                party._fx.pulse()
            except Exception:
                pass
        bui.getsound('ding').play()
        bui.screenmessage(_T('tex_applied', n=name[:36]),
                          color=(0.55, 0.9, 1.0))
        self.close()


class _TranslationSettingsWindow(_Overlay):
    """Translation preferences drawn with the shared EPW surface UI."""

    def __init__(self, party: Any) -> None:
        self._party_ref = weakref.ref(party)
        self._popup_type = 'trans_lang'
        self._active_key: Optional[str] = None
        self._picker: Optional[_EPWPopupMenuWindow] = None
        self._language_buttons: Dict[str, bui.Widget] = {}

        w, h = 500.0, 320.0
        # Keep every label anchored to the left edge of its own full-width
        # text widget. TextWidget position is the lower-left corner when a
        # non-zero size is supplied; using w/2 here was the source of the
        # previous right-shift and clipping.
        super().__init__(w, h, [
            (12, h - 60, w - 24, 48, 12, 'head'),
            (12, 158, w - 24, 78, 12, 'card'),
            (12, 72, w - 24, 78, 12, 'card'),
            (12, 10, w - 24, 54, 12, 'field'),
        ], use_texture=False)

        self.text('text', position=(w / 2, h - 36), size=(0, 0),
                  scale=0.98, text='TRANSLATION SETTINGS',
                  h_align='center', v_align='center')
        self.button(
            position=(18, h - 55), size=(38, 38), label='✕',
            text_scale=0.86, color=(0.38, 0.25, 0.23),
            textcolor=(1.0, 0.94, 0.92),
            on_activate_call=self.close)

        # Column captions line up exactly with the source/target controls.
        self.text('light', position=(28, 241), size=(210, 14),
                  scale=0.48, text='FROM', h_align='center',
                  v_align='center')
        self.text('light', position=(262, 241), size=(210, 14),
                  scale=0.48, text='TO', h_align='center',
                  v_align='center')

        self._build_language_row(
            y=158, row_title='OTHERS', row_subtitle='INCOMING CHAT',
            src_key=_CFG_TRANS_SRC_O, tgt_key=_CFG_TRANS_TGT_O,
            src_default='Auto Detect', tgt_default='English')
        self._build_language_row(
            y=72, row_title='YOU', row_subtitle='YOUR MESSAGES',
            src_key=_CFG_TRANS_SRC_Y, tgt_key=_CFG_TRANS_TGT_Y,
            src_default='Auto Detect', tgt_default='English')

        self.text(
            'light', position=(28, 21), size=(444, 30),
            scale=0.46,
            text='Set languages for incoming chat and your outgoing messages.',
            maxwidth=432, h_align='center', v_align='center')
        bui.containerwidget(
            edit=self._root,
            on_cancel_call=bui.WeakCallStrict(self.close))

    def _build_language_row(self, *, y: float, row_title: str,
                            row_subtitle: str, src_key: str, tgt_key: str,
                            src_default: str, tgt_default: str) -> None:
        cfg = babase.app.config
        # Each row has a full-width label line and two equally sized
        # language controls below it. This avoids the old 80px subtitle area
        # colliding with the dropdown buttons on phone-sized UI scales.
        self.text('text', position=(28, y + 51), size=(132, 16),
                  scale=0.56, text=row_title, h_align='left',
                  v_align='center')
        self.text('light', position=(168, y + 51), size=(304, 16),
                  scale=0.48, text=row_subtitle, h_align='right',
                  v_align='center')

        source_names = list(_TRANS_LANG_NAMES)
        target_names = [n for n in _TRANS_LANG_NAMES if n != 'Auto Detect']
        source = cfg.get(src_key, src_default)
        target = cfg.get(tgt_key, tgt_default)
        if source not in source_names:
            source = src_default
        if target not in target_names:
            target = tgt_default

        src_button = self.button(
            position=(28, y + 8), size=(210, 34), label=source,
            text_scale=0.62, color=self._pal['accent'],
            textcolor=self._pal['text'],
            on_activate_call=lambda k=src_key, b=None: None)
        tgt_button = self.button(
            position=(262, y + 8), size=(210, 34), label=target,
            text_scale=0.62, color=self._pal['accent'],
            textcolor=self._pal['text'],
            on_activate_call=lambda k=tgt_key, b=None: None)

        # Assign callbacks after the surfaces exist; avoid capturing the
        # settings window strongly in widget callbacks.
        src_obj = _surface_button_object(src_button)
        tgt_obj = _surface_button_object(tgt_button)
        if src_obj is not None:
            src_obj._callback = _weak_method_call(
                self, '_open_language_picker', src_key, source_names,
                src_button)
        if tgt_obj is not None:
            tgt_obj._callback = _weak_method_call(
                self, '_open_language_picker', tgt_key, target_names,
                tgt_button)
        try:
            bui.textwidget(edit=src_button, on_activate_call=(
                src_obj._activate if src_obj is not None else None))
            bui.textwidget(edit=tgt_button, on_activate_call=(
                tgt_obj._activate if tgt_obj is not None else None))
        except Exception:
            pass
        self._language_buttons[src_key] = src_button
        self._language_buttons[tgt_key] = tgt_button

    def _open_language_picker(self, config_key: str, choices: List[str],
                              button: bui.Widget) -> None:
        try:
            if self._picker is not None:
                self._picker.on_popup_cancel()
            self._active_key = config_key
            current = str(babase.app.config.get(config_key, choices[0]))
            if current not in choices:
                current = choices[0]
            self._picker = _EPWPopupMenuWindow(
                position=button.get_screen_space_center(),
                scale=_popup_scale(),
                choices=choices,
                choices_display=_creat_Lstr_list(choices),
                current_choice=current,
                delegate=self,
                width=238.0,
                maxwidth=260.0)
        except Exception:
            _print_exception('Translation language picker failed')

    def popup_menu_closing(self, popup_window: Any) -> None:
        if self._picker is popup_window:
            self._picker = None

    def popup_menu_selected_choice(self, popup_window: Any,
                                    choice: str) -> None:
        del popup_window
        key = self._active_key
        self._active_key = None
        if not key:
            return
        cfg = babase.app.config
        cfg[key] = choice
        cfg.commit()
        button = self._language_buttons.get(key)
        if button is not None:
            _surface_button_edit(button, label=choice)
        try:
            bui.getsound('dingSmall').play()
        except Exception:
            pass

    def close(self) -> None:
        picker = self._picker
        self._picker = None
        if picker is not None:
            try:
                picker.on_popup_cancel()
            except Exception:
                pass
        super().close()
        party = self._party_ref()
        if party is not None and getattr(party, '_trans_win', None) is self:
            party._trans_win = None


_credits_card: Any = None


def _open_credits() -> None:
    global _credits_card
    bui.getsound('swish').play()
    _credits_card = _CreditsCard()


class _EditDialog(_Overlay):
    def __init__(self, hub: Any, name: str, addr: str, port: int) -> None:
        self._hub_ref = weakref.ref(hub)
        W, H = 440.0, 316.0
        super().__init__(W, H, [(12, H - 58, W - 24, 46, 12, 'head')] + [
            (118, H - 118 - i * 54, W - 142, 38, 10, 'field')
            for i in range(3)])
        self.text('text', position=(W / 2, H - 35), size=(0, 0), scale=1.0,
                  text=_T('edit_server'), h_align='center', v_align='center')
        self._fields = []
        for i, (label, val, mc) in enumerate((
                (_T('f_name'), name, 60), (_T('f_address'), addr, 100),
                (_T('f_port'), str(port), 5))):
            y = H - 118 - i * 54
            self.text('light', position=(106, y + 19), size=(0, 0),
                      scale=0.7, text=label, h_align='right',
                      v_align='center')
            self._fields.append(bui.textwidget(
                parent=self._root, editable=True, size=(W - 156, 38),
                position=(124, y), text=val, max_chars=mc,
                description=label, autoselect=True, h_align='left',
                v_align='center', maxwidth=W - 164, color=(1, 1, 1)))
        cancel = self.button(position=(24, 14), size=(180, 40),
                             label=babase.Lstr(resource='cancelText'),
                             on_activate_call=self.close)
        self._save = self.button(position=(W - 204, 14), size=(180, 40),
                                 label=_T('save'),
                                 on_activate_call=self._on_save)
        bui.widget(edit=cancel, right_widget=self._save)
        bui.widget(edit=self._save, left_widget=cancel)
        # Surface actions are TextWidgets; use the supported cancel callback
        # and make Enter on the final field activate Save.
        bui.containerwidget(
            edit=self._root, on_cancel_call=self.close,
            selected_child=self._fields[0])
        try:
            bui.textwidget(edit=self._fields[-1],
                           on_submit_call=self._on_save,
                           on_return_press_call=self._on_save)
        except Exception:
            pass

    def _on_save(self) -> None:
        hub = self._hub_ref()
        if hub is None:
            self.close()
            return
        try:
            name = (bui.textwidget(query=self._fields[0]) or '').strip()
            addr = (bui.textwidget(query=self._fields[1]) or '').strip()
            port = int(bui.textwidget(query=self._fields[2]))
            if not addr or port < 0 or port > 65535:
                raise ValueError
        except Exception:
            bui.screenmessage(_T('bad_addr'), color=(1, 0, 0))
            bui.getsound('error').play()
            return
        hub._apply_edit(name or addr, addr, port)
        self.close()


_HUB_SORTS = ['recent', 'name', 'joins', 'ping']
_HUB_SORT_NAMES = {'recent': 'Recent', 'name': 'A-Z',
                   'joins': 'Most joined', 'ping': 'Ping'}
_HUB_SHIFT = 100.0


class ServerHubWindow:

    def __init__(self, party: Any = None) -> None:
        cfg = babase.app.config
        ui = bui.app.ui_v1.uiscale
        self.W = 620
        self.H = (360 if ui is bui.UIScale.SMALL else
                  440 if ui is bui.UIScale.MEDIUM else 520)
        self._scale = (1.7 if ui is bui.UIScale.SMALL else
                       1.3 if ui is bui.UIScale.MEDIUM else 1.0)
        self._party_ref = weakref.ref(party) if party is not None else None
        self._restored = False
        tab = cfg.get(_CFG_HUB_TAB, 'history')
        self._tab = tab if tab in ('history', 'favorites') else 'history'
        sort = cfg.get(_CFG_HUB_SORT, 'recent')
        self._sort = sort if sort in _HUB_SORTS else 'recent'
        self._filter = ''
        self._selected: Optional[str] = None
        self._items: List[Dict[str, Any]] = []
        self._rows: Dict[str, Any] = {}
        self._shown: Dict[str, Any] = {}
        self._tick_n = 0
        self._dlg: Any = None
        self._edit_key = ''
        self._theme_name = _normalize_theme_name(
            cfg.get(_CFG_THEME, 'Aurora'))
        self._theme = _get_theme(self._theme_name)
        self._speed = float(cfg.get(_CFG_SPEED, 1.0))
        level = cfg.get(_CFG_FX, 2)
        level = level if level in (0, 1, 2) else 2
        self._color = _theme_rgb(self._theme, time.time() - _FX_T0,
                                 self._speed)
        _UI_COLOR[0] = self._color
        w, h, P = self.W, self.H, 10
        hy = h - P - 54
        ty = hy - 6 - 32
        top = ty - 6
        info_h = 32
        list_y = P + info_h + 6
        list_h = top - list_y
        side_w = 168
        list_w = w - 2 * 18 - side_w - 8
        side_x = 18 + list_w + 8
        self._side = (side_x, list_y, side_w, list_h)

        self._root = bui.containerwidget(
            size=(w, h), transition='in_scale',
            parent=bui.get_special_widget('overlay_stack'),
            scale=self._scale, background=False,
            stack_offset=(0, -10) if ui is bui.UIScale.SMALL else (0, 0))
        party_obj = self._party_ref() if self._party_ref else None
        if party_obj is not None:
            try:
                party_obj._fx.set_level(0)
            except Exception:
                pass
        search_x = 366
        self._skin = _Skin(
            self._root, w, h, self._theme, level,
            [(P, hy, w - 2 * P, 54, 14, 'head'),
             (18, list_y, list_w, list_h, 12, 'card'),
             (side_x, list_y, side_w, list_h, 12, 'card'),
             (18, P, w - 36, info_h, 10, 'field'),
             (search_x, ty, w - 18 - search_x, 32, 8, 'field')])
        self._fx = self._skin.fx
        self._skin.recolor(self._color)
        pal = self._skin.pal

        self._cancel = _make_surface_button(
            self._root, (P + 6, hy + 7), (40, 40),
            label=_special_char(bui.SpecialChar.CLOSE), color=pal['accent'],
            textcolor=pal['text'], on_activate_call=self.close)
        bui.containerwidget(edit=self._root, on_cancel_call=self.close_with_sound)
        self._title = bui.textwidget(
            parent=self._root, position=(w / 2, hy + 37), size=(0, 0),
            scale=0.95, text=_T('hub_title'), maxwidth=300, h_align='center',
            v_align='center', color=pal['text'])
        self._subtitle = bui.textwidget(
            parent=self._root, position=(w / 2, hy + 15), size=(0, 0),
            scale=0.45, text='', h_align='center', v_align='center',
            color=(0.85, 0.93, 1.0), maxwidth=300)
        self._tab_hist = _make_surface_button(
            self._root, (18, ty), (100, 32), label=_T('hub_history'),
            color=pal['accent'], textcolor=pal['text'], text_scale=0.78,
            on_activate_call=bui.CallStrict(self._set_tab, 'history'))
        self._tab_fav = _make_surface_button(
            self._root, (122, ty), (110, 32), label=_T('hub_favs'),
            color=pal['accent'], textcolor=pal['text'], text_scale=0.78,
            on_activate_call=bui.CallStrict(self._set_tab, 'favorites'))
        self._sort_btn = _make_surface_button(
            self._root, (236, ty), (124, 32), label='',
            color=pal['accent'], textcolor=pal['text'], text_scale=0.8,
            on_activate_call=self._cycle_sort)
        self._search = bui.textwidget(
            parent=self._root, position=(search_x + 8, ty),
            size=(w - 18 - search_x - 16, 32), editable=True, text='',
            maxwidth=w - 18 - search_x - 24, max_chars=40,
            description=_T('hub_search_desc'), h_align='left', v_align='center',
            autoselect=True, shadow=0.3, flatness=1.0, color=(1, 1, 1))
        self._search_hint = bui.textwidget(
            parent=self._root, position=(search_x + 12, ty + 16),
            size=(0, 0), text=_T('hub_search'), scale=0.7,
            color=(0.8, 0.9, 1.0, 0.55), h_align='left', v_align='center')

        self._list_w = list_w - 12
        self._sx_name = _row_size(_HUB_SHIFT, 0.85)
        self._sx_det = _row_size(_HUB_SHIFT, 0.55)
        self._scroll = bui.scrollwidget(
            parent=self._root, position=(24, list_y + 6),
            size=(list_w - 12, list_h - 12), color=(0.4, 0.6, 0.3),
            border_opacity=0.0)
        self._col = bui.columnwidget(
            parent=self._scroll, border=0,
            left_border=_row_left(self._sx_name, 0.85), margin=0)

        bx = side_x + 8
        bw = side_w - 16
        avail = list_h - 12
        join_h, gap = 34, 4
        bh = max(24, min(34, (avail - join_h - 5 * gap) / 5))
        y = list_y + list_h - 6 - join_h
        self._btn_join = _make_surface_button(
            self._root, (bx, y), (bw, join_h), label=_T('hub_join'),
            color=_join_color(self._color), textcolor=(1, 1, 1),
            text_scale=1.05, on_activate_call=self._join_selected)

        def side_btn(label, call, **kw):
            nonlocal y
            y -= gap + bh
            return _make_surface_button(
                self._root, (bx, y), (bw, bh), label=label,
                color=pal['accent'], textcolor=pal['text'], text_scale=0.85,
                on_activate_call=call)
        self._btn_fav = side_btn(_T('hub_fav'), self._toggle_fav)
        self._btn_edit = side_btn(_T('hub_edit'), self._edit_selected)
        self._btn_copy = side_btn(_T('menu_copyip'), self._copy_selected)
        self._btn_ping = side_btn(_T('hub_ping_all'), self._ping_all)
        self._btn_del = side_btn(_T('hub_delete'), self._delete_selected)
        _surface_button_edit(self._btn_del, color=_danger_color(self._color))
        self._info = bui.textwidget(
            parent=self._root, position=(w / 2, P + info_h / 2), size=(0, 0),
            scale=0.55, text='', h_align='center', v_align='center',
            maxwidth=w - 60, color=(0.9, 0.95, 1.0))
        self._accent_buttons = [
            self._cancel, self._tab_hist, self._tab_fav, self._sort_btn, self._btn_fav,
            self._btn_edit, self._btn_copy, self._btn_ping]

        self._refresh_tabs(pal)
        self._rebuild_list()
        self._timer: Any = bui.AppTimer(
            0.06, bui.WeakCallStrict(self._tick), repeat=True)

    def close(self) -> None:
        if not self._restored:
            self._restored = True
            party = self._party_ref() if self._party_ref else None
            if party is not None:
                try:
                    party._fx.set_level(party._fx_level)
                except Exception:
                    pass
        try:
            if self._root and not self._root.transitioning_out:
                bui.containerwidget(edit=self._root, transition='out_scale')
        except Exception:
            pass

    def close_with_sound(self) -> None:
        bui.getsound('swish').play()
        self.close()

    def _live_key(self) -> Optional[str]:
        try:
            if _L.connected and _L.addr:
                return _srv_key(_L.addr, _L.port)
        except Exception:
            pass
        return None

    def _load_items(self) -> List[Dict[str, Any]]:
        hist = _hist()
        favs = _saved_servers()
        fav_set = set()
        for v in favs.values():
            try:
                fav_set.add(_srv_key(v['addr'], v['port']))
            except Exception:
                pass
        items: List[Dict[str, Any]] = []
        if self._tab == 'history':
            for k, e in hist.items():
                try:
                    items.append(dict(
                        key=k, addr=str(e['addr']), port=int(e['port']),
                        name=str(e.get('name') or e['addr']),
                        count=int(e.get('count', 0)), last=float(e.get('last', 0)),
                        fav=_srv_key(e['addr'], e['port']) in fav_set))
                except Exception:
                    continue
        else:
            for k, v in favs.items():
                try:
                    pk = _srv_key(v['addr'], v['port'])
                    he = hist.get(pk) or {}
                    items.append(dict(
                        key=k, addr=str(v['addr']), port=int(v['port']),
                        name=str(v.get('name') or v['addr']),
                        count=int(he.get('count', 0)),
                        last=float(he.get('last', 0)), fav=True))
                except Exception:
                    continue
        for it in items:
            it['pkey'] = _srv_key(it['addr'], it['port'])
        q = self._filter.lower()
        if q:
            items = [i for i in items if q in i['name'].lower()
                     or q in i['addr'].lower() or q in str(i['port'])]
        if self._sort == 'name':
            items.sort(key=lambda i: i['name'].lower())
        elif self._sort == 'joins':
            items.sort(key=lambda i: -i['count'])
        elif self._sort == 'ping':
            def pk(i):
                c = _PING_CACHE.get(i['pkey'])
                return c['ms'] if c and c.get('ms') is not None else 1e9
            items.sort(key=pk)
        else:
            items.sort(key=lambda i: -i['last'])
        return items

    def _item(self, key: Optional[str]) -> Optional[Dict[str, Any]]:
        for it in self._items:
            if it['key'] == key:
                return it
        return None

    def _row_texts(self, it: Dict[str, Any]):
        sel = it['key'] == self._selected
        live = it['pkey'] == self._live_key()
        name = ('> ' if sel else '   ') + it['name'] + ('   [LIVE]' if live else '')
        ptxt, pcol = _ping_text(it['pkey'])
        bits = [f"{it['addr']}:{it['port']}"]
        if ptxt:
            bits.append(ptxt)
        if it['count']:
            bits.append(f"x{it['count']}")
        ago = _ago(it['last'])
        if ago:
            bits.append(ago)
        ncol = ((1, 1, 1) if sel else (0.5, 1.0, 0.7) if live
                else (1.0, 0.88, 0.4) if it['fav'] else (0.85, 0.92, 1.0))
        dcol = pcol if pcol else (0.7, 0.8, 0.9)
        return name, '   '.join(bits), ncol, dcol

    def _rebuild_list(self) -> None:
        for c in self._col.get_children():
            c.delete()
        self._rows = {}
        self._shown = {}
        self._items = self._load_items()
        if self._selected is None or self._item(self._selected) is None:
            self._selected = self._items[0]['key'] if self._items else None
        if not self._items:
            sx = _row_size(_HUB_SHIFT, 0.7)
            bui.textwidget(
                parent=self._col, size=(sx, 60), scale=0.7,
                text=('No servers match.' if self._filter else
                      'Nothing here yet. Join a server and it\nappears here automatically.'
                      if self._tab == 'history' else
                      'No favorites yet. Use the star button\nin the party window.'),
                h_align='left', v_align='center', color=(0.8, 0.9, 1.0))
        for idx, it in enumerate(self._items):
            name, det, ncol, dcol = self._row_texts(it)
            sel_call = bui.CallStrict(self._select, it['key'])
            act_call = bui.CallStrict(self._join_key, it['key'])
            n = bui.textwidget(
                parent=self._col, size=(self._sx_name, 22), text=name,
                scale=0.85, h_align='left', v_align='center', selectable=True,
                autoselect=True, color=ncol, maxwidth=self._list_w - 30,
                on_select_call=sel_call, on_activate_call=act_call)
            d = bui.textwidget(
                parent=self._col, size=(self._sx_det, 14), text=det,
                scale=0.55, h_align='left', v_align='center', color=dcol,
                maxwidth=self._list_w - 30, selectable=True,
                on_select_call=sel_call, on_activate_call=act_call)
            self._rows[it['key']] = (n, d)
            self._shown[it['key']] = (name, det)
            if idx < 12:
                _ping_async(it['addr'], it['port'])
        self._refresh_actions()

    def _refresh_rows(self) -> None:
        for it in self._items:
            r = self._rows.get(it['key'])
            if not r:
                continue
            name, det, ncol, dcol = self._row_texts(it)
            try:
                bui.textwidget(edit=r[0], text=name, color=ncol)
                if self._shown.get(it['key']) != (name, det):
                    bui.textwidget(edit=r[1], text=det, color=dcol)
                self._shown[it['key']] = (name, det)
            except Exception:
                pass

    def _select(self, key: str) -> None:
        if key != self._selected:
            self._selected = key
            self._refresh_rows()
            self._refresh_actions()

    def _refresh_actions(self) -> None:
        it = self._item(self._selected)
        try:
            _surface_button_edit(
                self._btn_fav,
                label=_T('hub_unfav') if (it and it['fav']) else _T('hub_fav'))
            _surface_button_edit(
                self._sort_btn, label=_T('hub_sort', s=_T('sort_' + self._sort)))
            if it:
                ptxt, _pcol = _ping_text(it['pkey'])
                info = f"{it['name']}  -  {it['addr']}:{it['port']}"
                if it['count']:
                    info += f"  -  joined {it['count']}x"
                if it['last']:
                    info += f"  -  {_ago(it['last'])}"
                if ptxt:
                    info += f"  -  {ptxt}"
            else:
                info = 'Select a server'
            bui.textwidget(edit=self._info, text=info)
            bui.textwidget(
                edit=self._subtitle,
                text=f'{len(_hist())} in history   |   {len(_saved_servers())} favorites')
        except Exception:
            pass

    def _refresh_tabs(self, pal: Dict[str, Any]) -> None:
        on = pal['text']
        off = _dim(pal['text'], 0.5)
        _surface_button_edit(
            self._tab_hist, textcolor=on if self._tab == 'history' else off)
        _surface_button_edit(
            self._tab_fav, textcolor=on if self._tab == 'favorites' else off)

    def _apply_style(self, rgb, el: float) -> None:
        pal = self._skin.pal
        for b in self._accent_buttons:
            _surface_button_edit(b, color=pal['accent'], textcolor=pal['text'])
        _surface_button_edit(self._btn_join, color=_join_color(rgb),
                             textcolor=(1, 1, 1))
        _surface_button_edit(self._btn_del, color=_danger_color(rgb),
                             textcolor=pal['text'])
        self._refresh_tabs(pal)
        bui.textwidget(edit=self._title, color=_light(rgb, 0.3),
                       scale=0.95 + 0.03 * math.sin(el * 2.2))

    def _tick(self) -> None:
        try:
            if not self._root.exists():
                self._timer = None
                return
            elapsed = time.time() - _FX_T0
            rgb = _theme_rgb(self._theme, elapsed, self._speed)
            self._color = rgb
            _UI_COLOR[0] = rgb
            self._fx.tick(elapsed, rgb, self._speed)
            self._tick_n += 1
            if self._tick_n % 4 == 0:
                self._skin.recolor(rgb)
            if self._tick_n % 3 == 0:
                self._apply_style(rgb, elapsed)
            if self._tick_n % 8 == 0:
                q = (bui.textwidget(query=self._search) or '').strip()
                bui.textwidget(edit=self._search_hint,
                               text='' if q else _T('hub_search'))
                if q != self._filter:
                    self._filter = q
                    self._rebuild_list()
                else:
                    self._refresh_rows()
        except Exception:
            pass

    def _no_selection(self) -> None:
        bui.screenmessage(_T('select_server'), color=(1, 1, 0))
        bui.getsound('error').play()

    def _set_tab(self, tab: str) -> None:
        self._tab = tab
        babase.app.config[_CFG_HUB_TAB] = tab
        babase.app.config.commit()
        self._selected = None
        bui.getsound('click01').play()
        self._fx.pulse()
        self._refresh_tabs(self._skin.pal)
        self._rebuild_list()

    def _cycle_sort(self) -> None:
        self._sort = _HUB_SORTS[(_HUB_SORTS.index(self._sort) + 1) % len(_HUB_SORTS)]
        babase.app.config[_CFG_HUB_SORT] = self._sort
        babase.app.config.commit()
        bui.getsound('click01').play()
        self._rebuild_list()

    def _join_key(self, key: str) -> None:
        it = self._item(key)
        if it is None:
            return self._no_selection()
        bui.getsound('swish').play()
        bui.screenmessage(_T('joining', n=it['name']), color=(0.5, 1, 0.7))
        join_server(it['addr'], it['port'])
        self.close()

    def _join_selected(self) -> None:
        self._join_key(self._selected)

    def _toggle_fav(self) -> None:
        it = self._item(self._selected)
        if it is None:
            return self._no_selection()
        if it['fav']:
            k = _find_favorite(it['addr'], it['port'])
            if k is not None:
                _saved_servers().pop(k, None)
                babase.app.config.commit()
            bui.getsound('shieldDown').play()
            bui.screenmessage(_T('fav_removed', n=it['name']), color=(1, 0.8, 0.3))
        else:
            status, old = favorites_save(it['addr'], it['port'], it['name'])
            bui.getsound('gunCocking').play()
            self._fx.burst(self._side[0] + self._side[2] / 2, self._side[1] + self._side[3] / 2)
            bui.screenmessage(_T('fav_saved', n=it['name']), color=(0, 1, 0))
        self._rebuild_list()

    def _copy_selected(self) -> None:
        it = self._item(self._selected)
        if it is None:
            return self._no_selection()
        if bui.clipboard_is_supported():
            bui.clipboard_set_text(f"{it['addr']}:{it['port']}")
            bui.screenmessage(babase.Lstr(resource='copyConfirmText'), color=(0, 1, 0))
        else:
            bui.screenmessage(f"{it['addr']}:{it['port']}", color=(0.8, 0.9, 1))

    def _ping_all(self) -> None:
        bui.getsound('click01').play()
        for it in self._items[:30]:
            _ping_async(it['addr'], it['port'], force=True)

    def _delete_selected(self) -> None:
        it = self._item(self._selected)
        if it is None:
            return self._no_selection()
        where = 'History' if self._tab == 'history' else 'Favorites'
        ConfirmWindow(
            babase.Lstr(value=f"Delete \"{it['name']}\" from {where}?"),
            bui.CallStrict(self._do_delete, it['key']), width=460, height=150)

    def _do_delete(self, key: str) -> None:
        store = _hist() if self._tab == 'history' else _saved_servers()
        store.pop(key, None)
        babase.app.config.commit()
        bui.getsound('shieldDown').play()
        self._selected = None
        self._rebuild_list()

    def _edit_selected(self) -> None:
        it = self._item(self._selected)
        if it is None:
            return self._no_selection()
        self._edit_key = it['key']
        self._dlg = _EditDialog(self, it['name'], it['addr'], it['port'])

    def _apply_edit(self, name: str, addr: str, port: int) -> None:
        old = self._edit_key
        newkey = _srv_key(addr, port)
        if self._tab == 'history':
            h = _hist()
            e = h.pop(old, None) or {}
            if newkey in h and newkey != old:
                t = h[newkey]
                t['name'] = name
                t['count'] = int(t.get('count', 0)) + int(e.get('count', 0))
                t['last'] = max(float(t.get('last', 0)), float(e.get('last', 0)))
            else:
                e.update(addr=addr, port=port, name=name)
                e.setdefault('count', 0)
                e.setdefault('first', time.time())
                e.setdefault('last', 0)
                h[newkey] = e
        else:
            s = _saved_servers()
            s.pop(old, None)
            s[newkey] = {'addr': addr, 'port': port, 'name': name}
        babase.app.config.commit()
        self._selected = newkey
        bui.getsound('gunCocking').play()
        self._rebuild_list()


_CHAT_LEFT = _row_left(900.0, 0.6)


class _PlayerCard:

    def __init__(self, party: 'BetterPartyWindow', ent: Dict[str, Any],
                 is_host: bool, anchor) -> None:
        self._party_ref = weakref.ref(party)
        self._last_col = party._color
        acc = str(ent.get('display_string') or '').strip()
        cid = ent.get('client_id')
        profs: List[str] = []
        for pl in (ent.get('players') or [])[:3]:
            nm = str(pl.get('name_full') or pl.get('name') or '').strip()
            if nm and nm not in profs:
                profs.append(nm)
        rows: List[Tuple[str, str]] = []
        if acc:
            rows.append((_T('pc_account'), acc))
        rows += [(_T('pc_profile'), p) for p in profs]
        if cid is not None:
            rows.append((_T('pc_client'), str(cid)))
        self._account_key = acc
        self._saved_nick = _fr_get_nick(acc) if acc else ''
        rows.append((_T('pc_nick'), '#' + self._saved_nick if self._saved_nick else _T('pc_notset')))
        title = profs[0] if profs else (acc or _T('pc_player'))
        self._popup_title = title
        W = 380
        H = 70 + len(rows) * 42 + 58
        ui = bui.app.ui_v1.uiscale
        scale = (1.7 if ui is bui.UIScale.SMALL else
                 1.3 if ui is bui.UIScale.MEDIUM else 1.0)
        self._root = root = bui.containerwidget(
            size=(W, H), transition='in_scale',
            parent=bui.get_special_widget('overlay_stack'),
            on_outside_click_call=None,
            scale=scale, background=False)
        self._cards: List[Tuple[_Card, str]] = [
            (_Card(root, 0, 0, W, H, 16, bw=2.0, kind='body'), 'body'),
            (_Card(root, 12, H - 62, W - 24, 50, 12, kind='head'), 'head')]
        ys, y = [], H - 62 - 8 - 38
        for _r in rows:
            self._cards.append(
                (_Card(root, 12, y, W - 24, 38, 10, kind='card'), 'card'))
            ys.append(y)
            y -= 42
        pal = _palette(party._color)
        self._paint(pal)

        self._btns: List[bui.Widget] = []
        close = _make_surface_button(
            root, (18, H - 56), (38, 38),
            label=_special_char(bui.SpecialChar.CLOSE),
            color=pal['accent'], textcolor=pal['text'],
            on_activate_call=self.close)
        bui.containerwidget(edit=root, on_cancel_call=self.close)
        self._btns.append(close)
        self._title = bui.textwidget(
            parent=root, position=(W / 2 + 14, H - 30), size=(0, 0),
            scale=0.9, text=bui.Lstr(value=title), maxwidth=W - 130,
            h_align='center', v_align='center', color=pal['text'])
        sub = _T('pc_host') if is_host else (_T('pc_client_n', c=cid) if cid is not None else '')
        bui.textwidget(
            parent=root, position=(W / 2 + 14, H - 49), size=(0, 0),
            scale=0.45, text=_T('pc_hint') + f'   '
            f'{("(" + sub + ")") if sub else ""}', maxwidth=W - 130,
            h_align='center', v_align='center', color=(0.85, 0.93, 1.0))
        self._labels: List[bui.Widget] = []
        for (label, val), yy in zip(rows, ys):
            self._labels.append(bui.textwidget(
                parent=root, position=(22, yy + 29), size=(0, 0), scale=0.42,
                text=label, h_align='left', v_align='center',
                color=pal['light']))
            bui.textwidget(
                parent=root, position=(22, yy + 13), size=(0, 0), scale=0.8,
                text=bui.Lstr(value=val), h_align='left', v_align='center',
                maxwidth=200, color=(1, 1, 1))
            if label == _T('pc_nick'):
                if self._saved_nick:
                    change = _make_surface_button(
                        root, (W - 12 - 8 - 58 * 2 - 6, yy + 4), (56, 30),
                        label=_T('change'), color=pal['accent'], textcolor=pal['text'],
                        text_scale=0.78, on_activate_call=self._edit_nick)
                    remove = _make_surface_button(
                        root, (W - 12 - 8 - 58, yy + 4), (56, 30),
                        label=_T('remove'), color=pal['accent'], textcolor=pal['text'],
                        text_scale=0.78, on_activate_call=self._remove_nick)
                    self._btns += [change, remove]
                else:
                    add_nick = _make_surface_button(
                        root, (W - 12 - 8 - 116, yy + 4), (116, 30),
                        label=_T('pc_addnick'), color=pal['accent'], textcolor=pal['text'],
                        text_scale=0.85, on_activate_call=self._edit_nick)
                    self._btns.append(add_nick)
            else:
                add = _make_surface_button(
                    root, (W - 12 - 8 - 58 * 2 - 6, yy + 4), (56, 30),
                    label=_T('add'), color=pal['accent'], textcolor=pal['text'],
                    text_scale=0.9, on_activate_call=bui.CallStrict(self._add, val))
                cp = _make_surface_button(
                    root, (W - 12 - 8 - 58, yy + 4), (56, 30),
                    label=_T('copy'), color=pal['accent'], textcolor=pal['text'],
                    text_scale=0.9, on_activate_call=bui.CallStrict(self._copy, val))
                self._btns += [add, cp]
        self._actions = _make_surface_button(
            root, (20, 10), (160, 38), label=_T('pc_kick'),
            color=pal['accent'], textcolor=pal['text'], text_scale=0.9,
            on_activate_call=bui.CallStrict(
                self._open_actions, cid, is_host, title))
        done = _make_surface_button(
            root, (W - 180, 10), (160, 38), label=_T('close'),
            color=pal['accent'], textcolor=pal['text'], text_scale=0.9,
            on_activate_call=self.close)
        self._btns += [self._actions, done]
        self._timer: Any = bui.AppTimer(
            0.25, bui.WeakCallStrict(self._tick), repeat=True)

    def _edit_nick(self) -> None:
        acc = self._account_key
        if not acc:
            bui.screenmessage(_T('pc_noid'),
                              color=(1.0, 0.4, 0.4))
            return

        from bauiv1lib.passwordprompt import PasswordPromptWindow

        def _on_result(value: str | None) -> None:
            if value is None:
                return
            nick = value.strip()
            if not nick:
                return
            _fr_set_nick(acc, nick)
            bui.screenmessage(_T('pc_nickset', n=nick),
                              color=(0.4, 1.0, 0.5))
            self.close()

        PasswordPromptWindow(
            description=babase.Lstr(value='Nickname for ' + (self._popup_title
                if hasattr(self, '_popup_title') else 'player')),
            on_result=_on_result)

    def _remove_nick(self) -> None:
        acc = self._account_key
        if not acc:
            return
        _fr_set_nick(acc, '')
        bui.screenmessage(_T('pc_nickrm'), color=(0.8, 0.8, 0.8))
        self.close()

    def _paint(self, pal) -> None:
        kinds = _kind_colors(pal)
        textured = _texture_mode_active()
        for card, kind in self._cards:
            fill, edge = kinds[kind]
            if textured:
                edge, fill = (0.46, 0.40, 0.38), (0.055, 0.05, 0.05)
            card.recolor(edge, fill, (1.0, 1.0, 1.0) if textured else pal['tex'])

    def _tick(self) -> None:
        try:
            if not self._root.exists():
                self._timer = None
                return
            party = self._party_ref()
            if party is not None:
                self._last_col = party._color
            pal = _palette(self._last_col)
            self._paint(pal)
            for b in self._btns:
                _surface_button_edit(b, color=pal['accent'], textcolor=pal['text'])
            bui.textwidget(edit=self._title, color=pal['text'])
            for lb in self._labels:
                bui.textwidget(edit=lb, color=pal['light'])
        except Exception:
            pass

    def _open_actions(self, cid, is_host: bool, name: str) -> None:
        party = self._party_ref()
        if party is not None:
            party._on_member_press(cid, is_host, self._actions, name)

    def _add(self, value: str) -> None:
        try:
            party = self._party_ref()
            if party is not None:
                party._append_to_field(value)
                party._fx.pulse()
        except Exception:
            pass
        bui.getsound('gunCocking').play()
        bui.screenmessage(_T('pc_added', v=value), color=(0, 1, 0))
        self.close()

    def _copy(self, value: str) -> None:
        if bui.clipboard_is_supported():
            bui.clipboard_set_text(value)
            bui.screenmessage(babase.Lstr(resource='copyConfirmText'),
                              color=(0, 1, 0))

    def close(self) -> None:
        try:
            if self._root and not self._root.transitioning_out:
                bui.containerwidget(edit=self._root, transition='out_scale')
        except Exception:
            pass


class _TransSettingsWindow(bui.Window):
    """Translation settings — _Skin + FX, same style as the chat window."""

    def __init__(self, party: Any) -> None:
        self._party_ref = weakref.ref(party)
        cfg = babase.app.config

        # ── Sizing ───────────────────────────────────────────────────────────
        W, H   = 480.0, 310.0
        PAD    = 14.0
        HDR_H  = 50.0
        ROW_H  = 96.0      # height of each language row card
        GAP    = 8.0       # gap between rows
        BTN_H  = 38.0
        BTN_W  = 172.0
        HINT_H = 24.0

        # Row card positions (bottom-up: y=0 is bottom of window)
        # hint at bottom, then row1 (You), gap, row0 (Others), gap, header
        row1_y = HINT_H + GAP                         # You row
        row0_y = row1_y + ROW_H + GAP                 # Others row

        ui = bui.app.ui_v1.uiscale
        scale = (1.6 if ui is bui.UIScale.SMALL else
                 1.25 if ui is bui.UIScale.MEDIUM else 1.0)

        super().__init__(root_widget=bui.containerwidget(
            size=(W, H),
            transition='in_scale',
            parent=bui.get_special_widget('overlay_stack'),
            scale=scale))

        root = self.get_root_widget()
        theme = _get_theme(babase.app.config.get(_CFG_THEME, 'Aurora'))
        fx_lv = babase.app.config.get(_CFG_FX, 1)

        # ── _Skin: body + row cards + header card ─────────────────────────────
        self._skin = _Skin(root, W, H, theme, fx_lv, [
            (PAD, row0_y, W - PAD * 2, ROW_H, 10, 'card'),   # Others
            (PAD, row1_y, W - PAD * 2, ROW_H, 10, 'field'),  # You
            (0,   H - HDR_H, W, HDR_H, 16, 'head'),          # header
        ])
        pal = self._skin.pal
        self._accent_btns: List[bui.Widget] = []
        self._timer: Any = bui.AppTimer(
            0.25, bui.WeakCallStrict(self._tick), repeat=True)

        # ── Close button ─────────────────────────────────────────────────────
        close_btn = bui.buttonwidget(
            parent=root, position=(W - 44, H - HDR_H + 8), size=(34, 34),
            label='✕', button_type='square', autoselect=True,
            color=pal['accent'], textcolor=(1, 1, 1),
            on_activate_call=self.close)
        bui.containerwidget(edit=root, cancel_button=close_btn)
        self._accent_btns.append(close_btn)

        # ── Title ─────────────────────────────────────────────────────────────
        self._title_txt = bui.textwidget(
            parent=root, position=(PAD + 10, H - HDR_H + 8),
            size=(W - 70, HDR_H - 16),
            text=_T('ts_title'),
            scale=0.78, color=pal['text'],
            h_align='left', v_align='center')

        # ── Column labels FROM / TO ───────────────────────────────────────────
        mid   = W / 2
        lbl_y = row0_y + ROW_H + 4
        self._from_lbl = bui.textwidget(
            parent=root, position=(mid - BTN_W - 10, lbl_y),
            size=(BTN_W, 14), text=_T('ts_from'),
            scale=0.50, color=pal['accent'],
            h_align='center', v_align='center')
        self._to_lbl = bui.textwidget(
            parent=root, position=(mid + 10, lbl_y),
            size=(BTN_W, 14), text=_T('ts_to'),
            scale=0.50, color=pal['accent'],
            h_align='center', v_align='center')

        # ── Hint at bottom ────────────────────────────────────────────────────
        self._hint_txt = bui.textwidget(
            parent=root, position=(0, 4), size=(W, HINT_H - 4),
            text=_T('ts_hint'),
            scale=0.43, color=tuple(c * 0.55 for c in pal['text']),
            h_align='center', v_align='center')

        # ── Dropdown state: {cfg_key: [cur_label, btn_widget]} ───────────────
        self._dd: Dict[str, List[Any]] = {}
        _src_all = _TRANS_LANG_NAMES
        _tgt_all = [n for n in _TRANS_LANG_NAMES if n != 'Auto Detect']

        def _dropdown(x: float, y: float, choices: List[str],
                      cfg_key: str, default: str) -> bui.Widget:
            cur   = cfg.get(cfg_key, default)
            state: List[Any] = [cur, None]
            self._dd[cfg_key] = state

            def _refresh() -> None:
                try:
                    bui.buttonwidget(edit=state[1], label=state[0],
                                     color=pal['accent'],
                                     textcolor=(1, 1, 1))
                except Exception:
                    pass

            def _open() -> None:
                PW     = BTN_W + 24
                ITEM_H = 32.0
                PH     = min(len(choices) * ITEM_H + 8, 260.0)
                pop_y  = y + BTN_H + 4 if y < H * 0.5 else y - PH - 4

                pop = bui.containerwidget(
                    parent=root,
                    position=(x - 12, pop_y),
                    size=(PW, PH),
                    color=pal['card'])

                scroll = bui.scrollwidget(
                    parent=pop, position=(2, 2),
                    size=(PW - 4, PH - 4),
                    color=pal['body'], border_opacity=0.0)
                col = bui.columnwidget(parent=scroll, border=0, margin=0)

                def _pick(v: str) -> None:
                    state[0] = v
                    cfg[cfg_key] = v
                    cfg.commit()
                    _refresh()
                    try:
                        pop.delete()
                    except Exception:
                        pass

                for ch in choices:
                    is_sel = (ch == state[0])
                    bui.buttonwidget(
                        parent=col, size=(PW - 4, ITEM_H),
                        button_type='square', autoselect=True, label=ch,
                        color=pal['accent'] if is_sel else pal['field'],
                        textcolor=(1, 1, 1),
                        text_scale=0.56,
                        on_activate_call=bui.CallStrict(_pick, ch))

            btn = bui.buttonwidget(
                parent=root, position=(x, y), size=(BTN_W, BTN_H),
                button_type='square', autoselect=True,
                label=cur, color=pal['accent'], textcolor=(1, 1, 1),
                text_scale=0.60, on_activate_call=_open)
            state[1] = btn
            self._accent_btns.append(btn)
            return btn

        # ── Row builder ───────────────────────────────────────────────────────
        def _build_row(card_y: float, label: str, icon_tex: str,
                       cfg_src: str, cfg_tgt: str,
                       def_src: str, def_tgt: str) -> None:
            btn_y = card_y + (ROW_H - BTN_H) / 2

            try:
                bui.imagewidget(
                    parent=root,
                    position=(PAD + 6, card_y + (ROW_H - 36) / 2),
                    size=(36, 36),
                    texture=bui.gettexture(icon_tex))
            except Exception:
                pass

            bui.textwidget(
                parent=root, position=(PAD + 4, card_y + 6),
                size=(48, 14), text=label, scale=0.49,
                color=tuple(c * 0.60 for c in pal['text']),
                h_align='center', v_align='center')

            _dropdown(mid - BTN_W - 10, btn_y, _src_all, cfg_src, def_src)

            bui.textwidget(
                parent=root, position=(mid - 11, btn_y),
                size=(22, BTN_H), text='→', scale=0.80,
                color=pal['accent'], h_align='center', v_align='center')

            _dropdown(mid + 10, btn_y, _tgt_all, cfg_tgt, def_tgt)

        _build_row(row0_y, _T('ts_others'), 'usersButton',
                   _CFG_TRANS_SRC_O, _CFG_TRANS_TGT_O,
                   'Auto Detect', 'English')
        _build_row(row1_y, _T('ts_you'), 'cuteSpaz',
                   _CFG_TRANS_SRC_Y, _CFG_TRANS_TGT_Y,
                   'Auto Detect', 'English')

    def _tick(self) -> None:
        try:
            if not self.get_root_widget().exists():
                self._timer = None
                return
            theme = babase.app.config.get(_CFG_THEME, 'Aurora')
            self._skin.recolor(_get_theme(theme)['a'])
            pal = self._skin.pal
            for btn in self._accent_btns:
                try:
                    bui.buttonwidget(edit=btn, color=pal['accent'],
                                     textcolor=(1, 1, 1))
                except Exception:
                    pass
            try:
                bui.textwidget(edit=self._title_txt, color=pal['text'])
                bui.textwidget(edit=self._from_lbl, color=pal['accent'])
                bui.textwidget(edit=self._to_lbl, color=pal['accent'])
            except Exception:
                pass
        except Exception:
            pass

    def close(self) -> None:
        try:
            root = self.get_root_widget()
            if root and not root.transitioning_out:
                bui.containerwidget(edit=root, transition='out_scale')
        except Exception:
            pass


class BetterPartyWindow(bui.Window):

    PAD = 10
    HEAD_H = 54
    FOOT_H = 50
    INFO_H = 18
    DOCK_W = 56
    ROSTER_W = 232

    def __init__(self, origin: Sequence[float] = (0, 0)) -> None:
        self._uiopenstate = bui.UIOpenState('classicparty')
        self._closing = False
        self._texture_fx_suppressed = False
        ui = bui.app.ui_v1.uiscale
        self._W = 662
        self._H = (360 if ui is bui.UIScale.SMALL else
                   440 if ui is bui.UIScale.MEDIUM else 520)
        scale = (1.7 if ui is bui.UIScale.SMALL else
                 1.3 if ui is bui.UIScale.MEDIUM else 1.0)

        cfg = babase.app.config
        self._theme_name = _normalize_theme_name(
            cfg.get(_CFG_THEME, 'Aurora'))
        if self._theme_name not in THEMES and self._theme_name != 'Custom':
            self._theme_name = 'Aurora'
        self._theme = _get_theme(self._theme_name)
        lvl = cfg.get(_CFG_FX, 2)
        self._fx_level = lvl if lvl in (0, 1, 2) else 2
        self._speed = float(cfg.get(_CFG_SPEED, 1.0))
        self._auto = bool(cfg.get(_CFG_AUTO, False))
        self._auto_t = time.time()
        self._color = _theme_rgb(self._theme, time.time() - _FX_T0,
                                 self._speed)
        _UI_COLOR[0] = self._color
        self._bg_color_a = self._theme['a']
        self._bg_color_b = self._theme['b']
        self._blend_from: Any = None
        self._blend_t0 = 0.0
        self._n = 0
        self._popup_type: Optional[str] = None
        self._menu_popup: Optional[PopupMenuWindow] = None
        self._popup_cid: Optional[int] = None
        self._popup_is_host = False
        self._popup_name = ''
        self._pending_wave_pick: Optional[str] = None
        self._chat_rows: List[bui.Widget] = []
        self._chat_msgs: List[str] = []
        self._recall_i: Optional[int] = None
        self._recall_orig = ''
        self._hl: Optional[Tuple[bui.Widget, str]] = None
        self._reply_to: Optional[str] = None      # sender name being replied to
        self._reply_orig: str = ''                 # original message being replied to
        self._reply_bar: Optional[bui.Widget] = None
        self._inbox_btn: Optional[bui.Widget] = None
        self._trans_btn: Optional[bui.Widget] = None
        self._trans_last_press: float = 0.0        # for double-tap detection
        self._up_btn: Optional[bui.Widget] = None
        self._down_btn: Optional[bui.Widget] = None
        self._menu_msg: str = ''
        self._menu_msg_widget: Optional[bui.Widget] = None
        self._menu_msg_sender: str = ''
        self._roster: Any = None
        self._roster_widgets: List[bui.Widget] = []
        self._ros_tab = 'players'
        self._fr_sig: Any = None
        self._fr_cards: List[Any] = []
        self._fr_tabtxt: Dict[str, Any] = {}
        self._display_old = False
        self._was_connected = False
        self._was_muted = False
        self._last_title: Any = None
        self._toast: Optional[Tuple[str, Any, float]] = None
        self._my_name = ''
        try:
            self._my_name = (bui.app.plus.get_v1_account_name() or '').strip()
        except Exception:
            pass

        super().__init__(
            root_widget=bui.containerwidget(
                size=(self._W, self._H),
                transition='in_scale',
                parent=bui.get_special_widget('overlay_stack'),
                scale_origin_stack_offset=origin,
                scale=scale,
                stack_offset=((0, -10) if ui is bui.UIScale.SMALL else (0, 0)),
                darken_behind=True,
                background=False),
            prevent_main_window_auto_recreate=False)
        try:
            self._build()
            _epw_snow_start(self)
            # Load existing chat history once on open (avoid duplicates from on_chat_message)
            if not babase.app.config.resolve('Chat Muted'):
                self._reload_chat_messages()
        except Exception:
            _epw_snow_clear(self)
            try:
                bui.containerwidget(edit=self._root_widget, transition='out_scale')
            except Exception:
                pass
            raise

    def _build(self) -> None:
        W, H, P = self._W, self._H, self.PAD
        root = self._root_widget
        hy = H - P - self.HEAD_H
        cy0 = P + self.FOOT_H + self.INFO_H + 6
        cy1 = hy - 8
        ch = cy1 - cy0
        dock_x = P
        chat_x = P + self.DOCK_W + 8
        ros_x = W - P - self.ROSTER_W
        chat_w = ros_x - 8 - chat_x
        quick_w, send_w = 64, 70
        arrow_w = 28
        qx = P + 8
        sx = W - P - 8 - send_w
        # History arrows (up/down) between Quick and text field
        fx_ = qx + quick_w + 6 + arrow_w * 2 + 4
        fw = sx - 8 - fx_
        self._geo = dict(hy=hy, cy0=cy0, cy1=cy1, ch=ch, chat_x=chat_x,
                         chat_w=chat_w, ros_x=ros_x, sx=sx, send_w=send_w)

        bh, step = 34, 39
        dbx = dock_x + 7
        menu_x = W - P - 6 - 40
        style_x = menu_x - 8 - 64
        # Six fixed-fit dock actions; deliberately no dock scroll-widget.
        halos = [(dbx + 21, cy1 - 5 - bh * 3, 64),
                 (sx + send_w / 2, P + 25, 92), (style_x + 32, hy + 27, 100)]

        self._skin = _Skin(
            root, W, H, self._theme, self._fx_level,
            [(P, hy, W - 2 * P, self.HEAD_H, 14, 'head'),
             (dock_x, cy0, self.DOCK_W, ch, 12, 'card'),
             (chat_x, cy0, chat_w, ch, 12, 'card'),
             (ros_x, cy0, self.ROSTER_W, ch, 12, 'card'),
             (P, P, W - 2 * P, self.FOOT_H, 14, 'head'),
             (fx_, P + 6, fw, self.FOOT_H - 12, 10, 'field')],
            # Only the large central chat panel receives the selected texture.
            # Header, dock, roster, footer, and dialogs stay clean and untextured.
            halos=halos, texture_card_index=2)
        self._fx = self._skin.fx
        self._skin.recolor(self._color)
        pal = self._skin.pal

        self._close_btn = bui.buttonwidget(
            parent=root, position=(P + 6, hy + 7), size=(40, 40),
            label=_special_char(bui.SpecialChar.CLOSE),
            button_type='square', autoselect=True,
            color=pal['accent'], textcolor=pal['text'],
            on_activate_call=self._close_button_pressed)
        bui.containerwidget(edit=root,
                            cancel_button=self._close_btn,
                            on_cancel_call=bui.WeakCallStrict(self.close_with_sound))
        self._spark_x0 = P + 6 + 40 + 12
        self._spark_y0 = hy + 11
        self._spark = [bui.imagewidget(
            parent=root, position=(self._spark_x0 + i * 4.4, self._spark_y0),
            size=(3.2, 2), texture=bui.gettexture('white'),
            color=(0.5, 0.5, 0.5), opacity=0.0) for i in range(24)]
        self._title = bui.textwidget(
            parent=root, position=(W / 2, hy + 37), size=(0, 0), scale=0.95,
            text=bui.Lstr(resource='partyWindow.titleText'), maxwidth=230,
            h_align='center', v_align='center', color=pal['text'])
        self._sub = bui.textwidget(
            parent=root, position=(W / 2, hy + 15), size=(0, 0), scale=0.45,
            text='', maxwidth=300, h_align='center', v_align='center',
            color=(0.85, 0.93, 1.0))
        self._menu_btn = _make_surface_button(
            root, (menu_x, hy + 7), (40, 40), label='',
            icon=bui.gettexture('settingsIcon'), iconscale=0.9,
            color=pal['accent'], textcolor=pal['text'],
            on_activate_call=self._on_menu_press)
        self._style_btn = _make_surface_button(
            root, (style_x, hy + 9), (64, 36), label=_T('style'),
            color=pal['accent'], textcolor=pal['text'], text_scale=0.9,
            on_activate_call=self._on_style_press)

        # ── Dock: fixed-fit buttons (no scroll widget/blue scrollbar) ───────
        dock_gap = 3.0
        dock_h = max(22.0, min(34.0, (ch - 8.0 - 6.0 * dock_gap) / 7.0))
        dock_y = cy1 - 4.0 - dock_h

        def dock(**kw):
            nonlocal dock_y
            button = _make_surface_button(
                parent=root, position=(dock_x + 7.0, dock_y),
                size=(42.0, dock_h), color=pal['accent'],
                textcolor=pal['text'], **kw)
            dock_y -= dock_h + dock_gap
            return button

        self._ping_btn = dock(label='--', text_scale=0.95,
                              on_activate_call=self._share_ping)
        self._ip_btn = dock(label='IP', text_scale=1.05,
                            on_activate_call=self._share_ip)
        self._save_btn = dock(label='', icon=bui.gettexture('star'),
                              iconscale=1.0, on_activate_call=self._save_server)
        # Hub button — angry_computer mesh drawn over a surface button
        _hub_y = dock_y
        self._hub_btn = dock(label='', on_activate_call=self._open_hub)
        try:
            from bauiv1 import _classicassets as _ca
            _hub_lineup_tex = _ca.textures.player_lineup.get()
            _hub_comp_mesh = _ca.meshes.angry_computer_transparent.get()
            _ico_sz = min(bh, dock_h) - 2
            bui.imagewidget(
                parent=root,
                position=(dock_x + 7.0 + (42 - _ico_sz) / 2,
                          _hub_y + (dock_h - _ico_sz) / 2),
                size=(_ico_sz, _ico_sz),
                texture=_hub_lineup_tex,
                mesh_transparent=_hub_comp_mesh)
        except Exception:
            # fallback: PARTY_ICON text
            _surface_button_edit(
                self._hub_btn,
                label=_special_char(bui.SpecialChar.PARTY_ICON),
                text_scale=1.4)
        self._cmd_btn = dock(label='/', text_scale=1.3,
                             on_activate_call=_weak_method_call(self, '_open_list', 'cmds'))
        # Inbox button in dock
        self._inbox_btn = dock(label='', icon=bui.gettexture('quoteBubble'),
                               iconscale=1.0,
                               on_activate_call=_fr_open_inbox)

        # Translate button in dock — icon: chTitleChar3 (falls back to text)
        try:
            _trans_icon = bui.gettexture('chTitleChar3')
            self._trans_btn = dock(label='', icon=_trans_icon, iconscale=1.1,
                                   on_activate_call=self._on_trans_btn)
        except Exception:
            self._trans_btn = dock(label='Tr', text_scale=0.9,
                                   on_activate_call=self._on_trans_btn)

        self._chat_w = chat_w - 10
        self._scroll = bui.scrollwidget(
            parent=root, position=(chat_x + 5, cy0 + 5),
            size=(chat_w - 10, ch - 10), color=(0.4, 0.6, 0.3),
            border_opacity=0.0)
        self._col = bui.columnwidget(
            parent=self._scroll, border=0, left_border=_CHAT_LEFT, margin=0)
        self._muted_text = bui.textwidget(
            parent=root, position=(chat_x + chat_w / 2, cy0 + ch / 2),
            size=(0, 0), h_align='center', v_align='center',
            text=bui.Lstr(resource='chatMutedText'), color=(1, 1, 1, 0.0))

        _fr_make_tabs(self, root, ros_x, cy1, pal)
        self._rscroll = bui.scrollwidget(
            parent=root, position=(ros_x + 5, cy0 + 5),
            size=(self.ROSTER_W - 10, ch - 32), color=(0.4, 0.6, 0.3),
            border_opacity=0.0)
        self._ros_sx = self.ROSTER_W - 34
        self._rcol = bui.columnwidget(
            parent=self._rscroll, border=0,
            left_border=_row_left(self._ros_sx, 0.62), margin=0)
        self._empty_ros = bui.textwidget(
            parent=root, position=(ros_x + self.ROSTER_W / 2, cy0 + ch / 2 - 10),
            size=(0, 0), scale=0.6, text=_T('nobody'),
            h_align='center', v_align='center', color=(1, 1, 1, 0.45),
            maxwidth=self.ROSTER_W - 20)

        self._info = bui.textwidget(
            parent=root, position=(W / 2 - 170, P + self.FOOT_H + 2),
            size=(340, 16), scale=0.5, text='', h_align='center',
            v_align='center', maxwidth=330, color=(0.8, 0.9, 1.0),
            selectable=True, click_activate=True,
            on_activate_call=bui.WeakCallStrict(self._copy_ip))

        self._quick_btn = _make_surface_button(
            root, (qx, P + 7), (quick_w, 36), label=_T('quick'),
            color=pal['accent'], textcolor=pal['text'], text_scale=0.9,
            on_activate_call=_weak_method_call(self, '_open_list', 'quick'))

        # ── History arrows ────────────────────────────────────────────────────
        _ax = qx + quick_w + 6
        self._up_btn = _make_surface_button(
            root, (_ax, P + 7), (arrow_w, 36),
            label=_special_char(bui.SpecialChar.UP_ARROW),
            color=pal['accent'], textcolor=pal['text'], text_scale=1.2,
            on_activate_call=_weak_method_call(self, '_recall', True))
        self._down_btn = _make_surface_button(
            root, (_ax + arrow_w + 2, P + 7), (arrow_w, 36),
            label=_special_char(bui.SpecialChar.DOWN_ARROW),
            color=pal['accent'], textcolor=pal['text'], text_scale=1.2,
            on_activate_call=_weak_method_call(self, '_recall', False))

        # ── Text field ────────────────────────────────────────────────────────
        text_field_args = dict(
            parent=root, position=(fx_ + 8, P + 6),
            size=((fw - 16) / 0.8, (self.FOOT_H - 12) / 0.8),
            editable=True, text='', maxwidth=(fw - 24) / 0.8,
            shadow=0.3, flatness=1.0,
            description=bui.Lstr(resource='partyWindow.chatMessageText'),
            autoselect=True, v_align='center', corner_scale=0.8)
        # Match the official PartyWindow's chat-edit mode where available;
        # older supported clients without this enum retain the normal field.
        try:
            text_field_args['string_edit_kind'] = bui.StringEditKind.CHAT.value
        except Exception:
            pass
        self._text_field = bui.textwidget(**text_field_args)
        self._send_btn = _make_surface_button(
            root, (sx, P + 7), (send_w, 36),
            label=bui.Lstr(resource='partyWindow.sendText'),
            color=pal['accent'], textcolor=pal['text'],
            on_activate_call=self._send_chat_message)
        self._configure_auto_send()
        bui.containerwidget(edit=root, selected_child=self._text_field)

        self._accent_btns = [
            self._close_btn, self._menu_btn, self._style_btn, self._ping_btn,
            self._ip_btn, self._save_btn, self._hub_btn, self._cmd_btn,
            self._inbox_btn, self._trans_btn, self._quick_btn, self._up_btn,
            self._down_btn, self._send_btn]

        self._update_timer = bui.AppTimer(
            1.0, bui.WeakCallStrict(self._update), repeat=True)
        self._fx_timer: Any = bui.AppTimer(
            0.05, bui.WeakCallStrict(self._tick), repeat=True)
        self._update()

    def _tick(self) -> None:
        try:
            if not self._root_widget.exists():
                self.close()
                return
            el = time.time() - _FX_T0
            color = _theme_rgb(self._theme, el, self._speed)
            bf = self._blend_from
            if bf is not None:
                k = (time.time() - self._blend_t0) / 1.2
                if k >= 1.0:
                    self._blend_from = None
                else:
                    k = k * k * (3 - 2 * k)
                    color = tuple(bf[i] + (color[i] - bf[i]) * k
                                  for i in range(3))
            self._color = color
            _UI_COLOR[0] = color
            self._n += 1
            texture_active = _texture_mode_active()
            if texture_active != self._texture_fx_suppressed:
                self._texture_fx_suppressed = texture_active
                self._fx.set_level(0 if texture_active else self._fx_level)
            if not texture_active:
                self._fx.tick(el, color, self._speed)
            if self._n % 4 == 0:
                self._skin.recolor(color)
            if self._n % 3 == 0:
                self._apply_accents(color, el)
            if self._auto and time.time() - self._auto_t > 25.0:
                self._auto_t = time.time()
                i = (THEME_ORDER.index(self._theme_name) + 1
                     if self._theme_name in THEME_ORDER else 0)
                self._apply_theme(THEME_ORDER[i % len(THEME_ORDER)],
                                  quiet=True)
        except Exception:
            pass

    def _apply_accents(self, rgb, el) -> None:
        pal = self._skin.pal
        acc = pal['accent']
        for b in self._accent_btns:
            try:
                if b is self._ping_btn:
                    _surface_button_edit(b, color=acc)
                else:
                    _surface_button_edit(b, color=acc, textcolor=pal['text'])
            except Exception:
                pass
        try:
            bui.textwidget(edit=self._title, color=_light(rgb, 0.3),
                           scale=0.95 + 0.03 * math.sin(el * 2.2))
            _fr_restyle(self, pal)
        except Exception:
            pass

    def on_chat_message(self, msg: str) -> None:
        if babase.app.config.resolve('Chat Muted'):
            return
        if self._is_locally_muted_message(msg):
            return
        self._add_msg(msg)
        try:
            self._fx.pulse(self._geo['chat_x'] + self._geo['chat_w'] / 2,
                           self._geo['cy0'] + self._geo['ch'] / 2)
            me = self._my_name.lower()
            if (babase.app.config.get(_CFG_ALERTS, True) and me
                    and not msg.lower().startswith(me + ':')
                    and me in msg.split(':', 1)[-1].lower()):
                bui.getsound('ding').play()
                self._fx.burst(self._geo['chat_x'] + 60, self._geo['cy1'] - 20)
                self._set_toast('someone mentioned you', (1.0, 0.85, 0.3))
        except Exception:
            pass

    def _msg_color(self, msg: str):
        low = msg.lower()
        me = self._my_name.lower()
        winter = self._theme_name == 'Winter'
        if 'joined ip' in low or low.startswith(' joined'):
            return (0.55, 0.85, 1.0) if winter else (0.62, 0.75, 0.9)
        if me and low.startswith(me + ':'):
            return (0.65, 1.0, 0.75)
        if me and me in msg.split(':', 1)[-1].lower():
            return (1.0, 0.86, 0.35)
        if winter:
            sender = msg.split(':', 1)[0].strip()
            return ((0.60, 0.82, 1.0)
                    if sum(ord(char) for char in sender) % 2
                    else (0.72, 0.96, 1.0))
        return (0.94, 0.96, 1.0)

    def _display_chat_message(self, msg: str, content: Optional[str] = None,
                              index: int = 0) -> str:
        content = msg if content is None else content
        if self._theme_name != 'Winter':
            return content
        low = msg.lower()
        me = self._my_name.lower()
        if 'joined ip' in low or low.startswith(' joined'):
            icon = '❅'
        elif me and low.startswith(me + ':'):
            icon = '❄'
        elif me and me in msg.split(':', 1)[-1].lower():
            icon = '❅'
        else:
            icon = '❄' if index % 2 == 0 else '❅'
        return f'{icon} {content}'

    def _refresh_chat_theme(self) -> None:
        self._clear_highlight()
        icons = ('❅ ', '❄ ', '✧ ', '✦ ')
        for index, (row, msg) in enumerate(
                zip(self._chat_rows, self._chat_msgs)):
            try:
                content = bui.textwidget(query=row)
                if content is None:
                    content = msg
                for icon in icons:
                    if content.startswith(icon):
                        content = content[len(icon):]
                        break
                bui.textwidget(
                    edit=row,
                    text=self._display_chat_message(msg, content, index),
                    color=self._msg_color(msg))
            except Exception:
                _print_exception('Could not restyle Winter chat row')

    def _is_locally_muted_sender(self, sender: str) -> bool:
        sender_key = sender.strip().casefold()
        if not sender_key:
            return False
        account = ''
        for entry in self._roster or []:
            if not isinstance(entry, dict):
                continue
            account_id = str(entry.get('display_string') or '')
            aliases = {self._roster_name(entry).strip().casefold(),
                       account_id.strip().casefold()}
            for player in entry.get('players') or []:
                if isinstance(player, dict):
                    aliases.update(
                        str(player.get(key) or '').strip().casefold()
                        for key in ('name', 'name_full'))
            if sender_key in aliases:
                account = account_id
                break
        return _is_local_mute_match(
            sender, account, _local_muted_players())

    def _is_locally_muted_message(self, message: str) -> bool:
        return self._is_locally_muted_sender(
            _chat_message_sender(message))

    def _add_msg(self, msg: str) -> None:
        index = len(self._chat_msgs)
        txt = bui.textwidget(
            parent=self._col, h_align='left', v_align='center', scale=0.6,
            size=(900, 15),
            text=self._display_chat_message(msg, index=index), autoselect=True,
            maxwidth=self._chat_w * 0.94, shadow=0.3, flatness=1.0,
            color=self._msg_color(msg), selectable=True,
            on_activate_call=_weak_method_call(self, '_show_msg_menu', msg))
        self._chat_rows.append(txt)
        self._chat_msgs.append(msg)
        while len(self._chat_rows) > 60:
            old = self._chat_rows.pop(0)
            self._chat_msgs.pop(0)
            if self._hl is not None and self._hl[0] is old:
                self._hl = None
            old.delete()
        bui.containerwidget(edit=self._col, visible_child=txt)

    # ── Message context menu ──────────────────────────────────────────────────

    def _show_msg_menu(self, msg: str) -> None:
        """Show Reply / Translate / Save / Copy popup for a chat message."""
        try:
            # find txt widget for in-place translate
            txt_widget: Optional[bui.Widget] = None
            for i, m in enumerate(self._chat_msgs):
                if m == msg and i < len(self._chat_rows):
                    txt_widget = self._chat_rows[i]
                    break

            sender = msg.split(':', 1)[0].strip() if ':' in msg else ''

            choices = ['reply', 'translate', 'save', 'copy']
            display = [_T('mm_reply'), _T('mm_translate'), _T('mm_save'), _T('mm_copy')]

            # Store for _msg_menu_choice callback
            self._menu_msg = msg
            self._menu_msg_widget = txt_widget
            self._menu_msg_sender = sender or 'Unknown'

            self._popup('msg_menu', None, choices, display, choices[0])
        except Exception:
            _print_exception('BetterParty: _show_msg_menu error')

    # ── Reply feature ─────────────────────────────────────────────────────────

    def _start_reply(self, sender: str, orig_msg: str) -> None:
        """Show the reply bar above the text field."""
        try:
            self._reply_to = sender
            self._reply_orig = orig_msg
            self._cancel_reply()  # remove old bar if any
            root = self._root_widget
            W, P = self._W, self.PAD
            by = P + self.FOOT_H + 2
            bar_w = W - 2 * P - 8
            # reply bar container
            bar = bui.containerwidget(
                parent=root, position=(P + 4, by), size=(bar_w, 20),
                background=False)
            self._reply_bar = bar
            label = f'↩ Replying to {sender}'
            bui.textwidget(
                parent=bar, position=(4, 2), size=(bar_w - 48, 16),
                text=label, scale=0.55, h_align='left', v_align='center',
                color=(0.6, 0.9, 1.0), maxwidth=bar_w - 52)
            _make_surface_button(
                bar, (bar_w - 44, 0), (40, 20), label='✕',
                color=(0.4, 0.3, 0.3), textcolor=(1.0, 0.8, 0.8),
                text_scale=0.7, on_activate_call=self._cancel_reply)
        except Exception:
            _print_exception('BetterParty: _start_reply error')

    def _cancel_reply(self) -> None:
        """Remove the reply bar and clear reply state."""
        try:
            if self._reply_bar is not None:
                try:
                    self._reply_bar.delete()
                except Exception:
                    pass
                self._reply_bar = None
            self._reply_to = None
        except Exception:
            pass

    # ── Translate message in-place ────────────────────────────────────────────

    def _do_translate_msg(self, msg: str, txt_widget: Optional[Any]) -> None:
        """Translate a chat message and update its widget in-place."""
        try:
            cfg = babase.app.config
            src_name = cfg.get(_CFG_TRANS_SRC_O, 'Auto Detect')
            tgt_name = cfg.get(_CFG_TRANS_TGT_O, 'English')
            src_code = _TRANS_LANGS.get(src_name, 'auto')
            tgt_code = _TRANS_LANGS.get(tgt_name, 'en')
            if tgt_code == 'auto':
                tgt_code = 'en'
            # content only (strip "Name: " prefix)
            content = msg.split(':', 1)[1].strip() if ':' in msg else msg
            prefix = msg.split(':', 1)[0] + ': ' if ':' in msg else ''

            def _on_result(translated, err):
                if not translated:
                    bui.screenmessage(
                        _T('tr_net') if err == 'net' else _T('tr_parse'),
                        color=(1, 0.5, 0.3))
                    return
                try:
                    if txt_widget is not None and txt_widget.exists():
                        translated_text = prefix + translated
                        try:
                            row_index = self._chat_rows.index(txt_widget)
                            translated_text = self._display_chat_message(
                                msg, translated_text, row_index)
                        except ValueError:
                            pass
                        bui.textwidget(edit=txt_widget,
                                       text=translated_text)
                    bui.screenmessage(f'→ {tgt_name}', color=(0.4, 1.0, 0.6))
                except Exception:
                    _print_exception('BetterParty: translate update error')

            _translate_async(content, tgt_code, _on_result, src_code)
            bui.screenmessage(_T('tr_working'), color=(0.7, 0.9, 1.0))
        except Exception:
            _print_exception('BetterParty: _do_translate_msg error')

    # ── Translate compose field ───────────────────────────────────────────────

    def _translate_field(self) -> None:
        """Translate whatever is in the text field in-place."""
        try:
            text = (bui.textwidget(query=self._text_field) or '').strip()
            if not text:
                bui.screenmessage(_T('tr_nothing'), color=(1, 1, 0))
                return
            cfg = babase.app.config
            src_name = cfg.get(_CFG_TRANS_SRC_Y, 'Auto Detect')
            tgt_name = cfg.get(_CFG_TRANS_TGT_Y, 'English')
            src_code = _TRANS_LANGS.get(src_name, 'auto')
            tgt_code = _TRANS_LANGS.get(tgt_name, 'en')
            if tgt_code == 'auto':
                tgt_code = 'en'

            def _on_result(translated, err):
                if not translated:
                    bui.screenmessage(
                        _T('tr_net') if err == 'net' else _T('tr_parse'),
                        color=(1, 0.5, 0.3))
                    return
                try:
                    bui.textwidget(edit=self._text_field, text=translated)
                    bui.screenmessage(f'→ {tgt_name}', color=(0.4, 1.0, 0.6))
                except Exception:
                    pass

            _translate_async(text, tgt_code, _on_result, src_code)
            bui.screenmessage(_T('tr_working'), color=(0.7, 0.9, 1.0))
        except Exception:
            _print_exception('BetterParty: _translate_field error')

    def _on_trans_btn(self) -> None:
        """Single press = translate field; double press = settings popup."""
        now = time.time()
        if now - getattr(self, '_trans_last_press', 0.0) < 0.45:
            self._trans_last_press = 0.0
            self._show_trans_settings()
        else:
            self._trans_last_press = now
            self._translate_field()

    def _show_trans_settings(self) -> None:
        """Open translation settings using the shared EPW surface-button UI.""" 
        try:
            if getattr(self, '_trans_win', None) is not None:
                try:
                    self._trans_win.close()
                except Exception:
                    pass
            self._trans_win = _TranslationSettingsWindow(self)
        except Exception:
            _print_exception('BetterParty: _show_trans_settings error')

    # ── Save message ──────────────────────────────────────────────────────────

    def _save_msg(self, msg: str) -> None:
        """Save a chat message to babase.app.config."""
        try:
            import datetime
            cfg = babase.app.config
            saved: list = cfg.get(_CFG_SAVED_MSGS, [])
            # format: "senderName • content at YYYY/MM/DD:HH:MM"
            sender = msg.split(':', 1)[0].strip() if ':' in msg else ''
            content = msg.split(':', 1)[1].strip() if ':' in msg else msg
            now = datetime.datetime.now()
            ts = now.strftime('%Y/%m/%d:%H:%M')
            entry = f'{sender} • {content} at {ts}'
            # avoid exact duplicates
            if entry not in saved:
                saved.append(entry)
            # keep newest 50
            if len(saved) > _MAX_SAVED_MSGS:
                saved = saved[-_MAX_SAVED_MSGS:]
            cfg[_CFG_SAVED_MSGS] = saved
            cfg.commit()
            bui.screenmessage(_T('msg_saved'), color=(1.0, 0.9, 0.3))
            bui.getsound('ding').play()
        except Exception:
            _print_exception('BetterParty: _save_msg error')

    # ── Saved messages viewer ─────────────────────────────────────────────────

    def _open_saved_msgs(self) -> None:
        """Show saved messages; clicking one sends it."""
        try:
            root = self._root_widget
            W, H = self._W, self._H
            cfg = babase.app.config
            saved: list = cfg.get(_CFG_SAVED_MSGS, [])
            pw, ph = min(W - 40, 420), min(H - 40, 500)
            px = W / 2 - pw / 2
            py = H / 2 - ph / 2
            pop = bui.containerwidget(
                parent=root, position=(px, py), size=(pw, ph),
                is_top_level_window=True, background=True,
                color=((0.055, 0.05, 0.05) if _texture_mode_active()
                       else (0.15, 0.15, 0.2)), corner_radius=12)

            def _close_pop():
                try:
                    pop.delete()
                except Exception:
                    pass

            bui.textwidget(
                parent=pop, position=(pw / 2, ph - 20), size=(0, 0),
                text=_T('saved_title'), scale=0.75, h_align='center',
                v_align='center', color=(0.9, 0.95, 1.0))

            _make_surface_button(
                pop, (pw - 36, ph - 36), (30, 30), label='✕',
                color=(0.4, 0.3, 0.3), textcolor=(1.0, 0.8, 0.8),
                text_scale=0.7, on_activate_call=_close_pop)

            if not saved:
                bui.textwidget(
                    parent=pop, position=(pw / 2, ph / 2), size=(0, 0),
                    text=_T('saved_none'), scale=0.6,
                    h_align='center', v_align='center',
                    color=(0.6, 0.6, 0.7))
                return

            scroll = bui.scrollwidget(
                parent=pop, position=(8, 8), size=(pw - 16, ph - 46),
                color=(0.3, 0.4, 0.5), border_opacity=0.0)
            col = bui.columnwidget(parent=scroll, border=2, margin=0)
            for entry in reversed(saved):
                e = entry  # capture

                def _send_saved(ent=e):
                    _close_pop()
                    # extract content (after " • " and before " at ")
                    try:
                        content = ent.split(' • ', 1)[1].rsplit(' at ', 1)[0]
                    except Exception:
                        content = ent
                    bui.textwidget(edit=self._text_field, text=content)

                bui.textwidget(
                    parent=col, h_align='left', v_align='center',
                    scale=0.55, size=(pw - 32, 20),
                    text=entry, autoselect=True,
                    maxwidth=(pw - 36) / 0.55, shadow=0.2, flatness=1.0,
                    color=(0.88, 0.92, 1.0), selectable=True,
                    on_activate_call=_send_saved)

        except Exception:
            _print_exception('BetterParty: _open_saved_msgs error')

    def _copy_msg(self, msg: str) -> None:
        if bui.clipboard_is_supported():
            content = msg.split(':', 1)[1].strip() if ':' in msg else msg
            bui.clipboard_set_text(content)
            bui.screenmessage(babase.Lstr(resource='copyConfirmText'),
                              color=(0, 1, 0))

    def _clear_chat(self) -> None:
        self._hl = None
        self._chat_msgs = []
        while self._chat_rows:
            self._chat_rows.pop().delete()

    def _reload_chat_messages(self) -> None:
        self._clear_chat()
        if babase.app.config.resolve('Chat Muted'):
            return
        for message in bs.get_chat_messages():
            if not self._is_locally_muted_message(message):
                self._add_msg(message)

    def _clear_highlight(self) -> None:
        if self._hl is not None:
            row, msg = self._hl
            self._hl = None
            try:
                bui.textwidget(edit=row, color=self._msg_color(msg))
            except Exception:
                pass

    def _highlight(self, idx: Optional[int], msgs: List[str]) -> None:
        self._clear_highlight()
        if idx is None:
            return
        r = idx - (len(msgs) - len(self._chat_msgs))
        if not (0 <= r < len(self._chat_rows)) or self._chat_msgs[r] != msgs[idx]:
            try:
                r = self._chat_msgs.index(msgs[idx])
            except ValueError:
                return
        row = self._chat_rows[r]
        bui.textwidget(edit=row, color=(0.3, 1.0, 0.5))
        self._hl = (row, msgs[idx])
        bui.containerwidget(edit=self._col, visible_child=row)

    def _recall(self, older: bool) -> None:
        msgs = bs.get_chat_messages()
        if not msgs:
            bui.screenmessage(_T('chat_empty'), color=(1, 1, 0))
            bui.getsound('block').play()
            self._recall_i = None
            return
        n = len(msgs)
        if self._recall_i is None:
            self._recall_orig = bui.textwidget(query=self._text_field) or ''
            self._recall_i = n
        i = self._recall_i + (-1 if older else 1)
        if i < 0:
            i = n
        elif i > n:
            i = 0
        self._recall_i = i
        if i == n:
            text = self._recall_orig
            self._highlight(None, msgs)
        else:
            text = msgs[i].split(': ', 1)[1] if ': ' in msgs[i] else msgs[i]
            self._highlight(i, msgs)
        bui.textwidget(edit=self._text_field, text=text)
        bui.getsound('deek').play()

    def _configure_auto_send(self) -> None:
        """Bind Android keyboard submit to Send when Auto Send is enabled."""
        enabled = bool(babase.app.config.get(_CFG_AUTO_SEND, True))
        callback = (bui.WeakCallStrict(self._send_chat_message)
                    if enabled else None)
        try:
            # This is the same submit hook used by BombSquad's stock PartyWindow.
            bui.textwidget(edit=self._text_field, on_submit_call=callback)
        except TypeError:
            # Compatibility with older API-9 builds.
            bui.textwidget(edit=self._text_field,
                           on_return_press_call=callback)

    def _send_chat_message(self) -> None:
        text = (bui.textwidget(query=self._text_field) or '').strip()
        if not text:
            return
        try:
            self._fx.pulse(self._geo['sx'] + self._geo['send_w'] / 2, 30)
        except Exception:
            pass
        if text == '.ip':
            self._share_ip()
        elif text == '.ping':
            self._share_ping()
        elif text == '.save':
            self._save_server()
        else:
            if self._reply_to is not None:
                # Send reply quote then user message
                orig_content = ''
                try:
                    orig_content = self._reply_orig.split(':', 1)[1].strip() \
                        if ':' in self._reply_orig else self._reply_orig
                except Exception:
                    pass
                bs.chatmessage(f'> {self._reply_to} | {orig_content}')
                bs.chatmessage(text)
                self._cancel_reply()
            else:
                bs.chatmessage(text)
        bui.textwidget(edit=self._text_field, text='')
        self._recall_i = None
        self._clear_highlight()

    def _share_ping(self) -> None:
        ms = _L.ping_ms
        if ms is None:
            bui.screenmessage(_T('no_ping'), color=(1, 1, 0))
            bui.getsound('error').play()
            return
        bs.chatmessage(f'PING >>> ({round(ms)} ms)')

    def _share_ip(self) -> None:
        if not _L.connected:
            bui.screenmessage(_T('join_first'), color=(1, 1, 0))
            bui.getsound('error').play()
            return
        bs.chatmessage(f'IP {_L.addr} PORT {_L.port}')

    def _copy_ip(self) -> None:
        if _L.connected and bui.clipboard_is_supported():
            bui.clipboard_set_text(f'{_L.addr}:{_L.port}')
            bui.screenmessage(babase.Lstr(resource='copyConfirmText'),
                              color=(0, 1, 0))

    def _save_server(self) -> None:
        if not _L.connected or not _L.addr:
            bui.screenmessage(_T('join_first'), color=(1, 1, 0))
            bui.getsound('error').play()
            return
        name = _L.name or _L.addr
        try:
            status, old = favorites_save(_L.addr, _L.port, name)
        except Exception:
            _print_exception('favorites_save failed')
            bui.getsound('error').play()
            return
        history_record(_L.addr, _L.port, name, joined=False)
        sc = (self._geo_center(2))
        try:
            self._fx.pulse(*sc)
            if status != 'exists':
                self._fx.burst(*sc)
        except Exception:
            pass
        if status == 'added':
            bui.getsound('gunCocking').play()
            bui.screenmessage(_T('fav_added2', n=name, a=f'{_L.addr}:{_L.port}'),
                              color=(0, 1, 0))
        elif status == 'renamed':
            bui.getsound('ding').play()
            bui.screenmessage(_T('fav_renamed', o=old, n=name),
                              color=(0.4, 0.9, 1))
        else:
            bui.getsound('click01').play()
            bui.screenmessage(_T('fav_exists', n=name),
                              color=(1, 1, 0.4))

    def _geo_center(self, i: int):
        g = self._geo
        return (self.PAD + 7 + 21, g['cy1'] - 5 - 34 - i * 39 + 17)

    def _open_hub(self) -> None:
        bui.getsound('swish').play()
        self._hub = ServerHubWindow(self)

    def _popup(self, kind: str, widget, choices: List[str],
               display: List[str], current: str) -> None:
        self._popup_type = kind
        if widget is None:
            # centre of window
            pos = (self._W / 2, self._H / 2)
        else:
            pos = widget.get_screen_space_center()
        self._menu_popup = _EPWPopupMenuWindow(
            position=pos, scale=_popup_scale(),
            choices=choices, choices_display=_creat_Lstr_list(display),
            current_choice=current, delegate=self)

    def popup_menu_closing(self, _popup_window) -> None:
        self._menu_popup = None

    def popup_menu_selected_choice(self, popup_window, choice: str) -> None:
        del popup_window
        t = self._popup_type
        try:
            if t == 'member':
                self._member_choice(choice)
            elif t == 'menu':
                self._menu_choice(choice)
            elif t in ('style', 'theme', 'texture'):
                self._style_choice(choice)
            elif t in ('quick', 'cmds'):
                self._list_choice(t, choice)
            elif t in ('quick_rm', 'cmds_rm'):
                self._list_remove_choice(t, choice)
            elif t == 'msg_menu':
                self._msg_menu_choice(choice)
            elif t == 'trans_lang':
                pass  # handled inline by PopupMenu callbacks in _show_trans_settings
        except Exception:
            _print_exception('popup choice failed')

    def _on_menu_press(self) -> None:
        bui.getsound('swish').play()
        _OptionsMenu(self)

    def _menu_choice(self, choice: str) -> None:
        _options_choice(choice, self)
        if choice == 'mute':
            self._update()

    def _msg_menu_choice(self, choice: str) -> None:
        """Handle reply/translate/save/copy choice from message context menu."""
        msg = getattr(self, '_menu_msg', '')
        widget = getattr(self, '_menu_msg_widget', None)
        sender = getattr(self, '_menu_msg_sender', 'Unknown')
        if choice == 'reply':
            self._start_reply(sender, msg)
        elif choice == 'translate':
            self._do_translate_msg(msg, widget)
        elif choice == 'save':
            self._save_msg(msg)
        elif choice == 'copy':
            self._copy_msg(msg)

    def _on_member_press(self, cid, is_host: bool, widget, name: str) -> None:
        self._popup_cid = cid
        self._popup_is_host = is_host
        self._popup_name = name
        # store the account display_string for nick lookup
        roster = self._roster or []
        self._popup_acc = ''
        for ent in roster:
            if ent.get('client_id') == cid:
                self._popup_acc = str(ent.get('display_string') or '')
                break
        host_session = bs.get_foreground_host_session() is not None
        info = bs.get_connection_to_host_info_2()
        choices, disp = [], []
        if host_session or (info is not None and info.build_number >= 14248):
            choices.append('kick')
            disp.append(_T('mb_kick') if host_session else _T('mb_kickvote'))
        for cmd in ('kick', 'ban', 'ipban', 'mute', 'kill'):
            choices.append('c_' + cmd)
            disp.append(_T('mb_chatcmd', c=cmd))
        choices.append('copy')
        disp.append(_T('mb_copyname'))
        if self._popup_acc:
            muted = any(item['account'] == self._popup_acc
                        for item in _local_muted_players())
            choices.append('local_unmute' if muted else 'local_mute')
            disp.append(_T('mb_unmute_local' if muted else 'mb_mute_local'))
        # Nickname controls.
        try:
            existing = _fr_get_nick(self._popup_acc) if self._popup_acc else ''
        except Exception:
            existing = ''
        if existing:
            choices.extend(('nick_current', 'nick_change', 'nick_remove'))
            disp.extend((_T('mb_nick', n=existing), _T('change'), _T('remove')))
        else:
            choices.append('add_nick')
            disp.append(_T('pc_addnick'))
        self._popup('member', widget, choices, disp, choices[0])

    def _member_choice(self, choice: str) -> None:
        cid = self._popup_cid
        if choice == 'kick':
            if self._popup_is_host:
                bui.getsound('error').play()
                bui.screenmessage(
                    babase.Lstr(resource='internal.cantKickHostError'),
                    color=(1, 0, 0))
            elif cid is not None:
                if not bs.disconnect_client(cid, ban_time=5 * 60):
                    bui.getsound('error').play()
                    bui.screenmessage(
                        babase.Lstr(resource='getTicketsWindow.unavailableText'),
                        color=(1, 0, 0))
        elif choice.startswith('c_') and cid is not None:
            bs.chatmessage(f'/{choice[2:]} {cid}')
        elif choice == 'copy' and bui.clipboard_is_supported():
            bui.clipboard_set_text(self._popup_name)
            bui.screenmessage(babase.Lstr(resource='copyConfirmText'),
                              color=(0, 1, 0))
        elif choice in ('local_mute', 'local_unmute'):
            account = getattr(self, '_popup_acc', '')
            if not account:
                bui.screenmessage(_T('muted_no_account'),
                                  color=(1.0, 0.6, 0.4))
                return
            muted = choice == 'local_mute'
            try:
                _set_local_player_muted(account, self._popup_name, muted)
                self._reload_chat_messages()
            except Exception:
                _print_exception('EPW local mute update failed')
                bui.screenmessage(_T('muted_failed'),
                                  color=(1.0, 0.45, 0.35))
                return
            bui.screenmessage(
                _T('muted_added' if muted else 'muted_removed',
                   n=self._popup_name or account),
                color=(0.6, 1.0, 0.7))
        elif choice in ('add_nick', 'nick_change', 'nick_remove'):
            acc = getattr(self, '_popup_acc', '')
            if not acc:
                bui.screenmessage(_T('pc_noid'),
                                  color=(1, 0.4, 0.4))
                return
            if choice == 'nick_remove':
                _fr_set_nick(acc, '')
                bui.screenmessage(_T('pc_nickrm'),
                                  color=(0.8, 0.8, 0.8))
                try:
                    self._rebuild_roster()
                except Exception:
                    pass
                return
            disp_name = self._popup_name or acc
            party_ref = self

            def _on_nick_result(nick_text: str | None) -> None:
                if nick_text is None:
                    return
                nick = nick_text.strip()
                _fr_set_nick(acc, nick)
                if nick:
                    bui.screenmessage(
                        _T('pc_nickset', n=nick),
                        color=(0.4, 1.0, 0.5))
                else:
                    bui.screenmessage(
                        _T('pc_nickrm'),
                        color=(0.8, 0.8, 0.8))
                try:
                    party_ref._rebuild_roster()
                except Exception:
                    pass

            from bauiv1lib.passwordprompt import PasswordPromptWindow
            PasswordPromptWindow(
                description=babase.Lstr(
                    value=f'Nickname for {disp_name}'),
                on_result=_on_nick_result,
            )

    @staticmethod
    def _roster_name(entry: Dict[str, Any]) -> str:
        try:
            pl = entry['players']
            if pl:
                if len(pl) == 1:
                    return pl[0]['name_full']
                s = '/'.join(e['name'] for e in pl)
                return s[:25] + '...' if len(s) > 25 else s
            return entry['display_string']
        except Exception:
            return '???'

    def _rebuild_roster(self) -> None:
        try:
            _fr_render(self, True)
        except Exception:
            _print_exception('BetterParty: _fr_render error')

    def _append_to_field(self, text: str) -> None:
        cur = bui.textwidget(query=self._text_field) or ''
        sep = '' if (not cur or cur.endswith(' ')) else ' '
        bui.textwidget(edit=self._text_field, text=cur + sep + text)
        try:
            bui.containerwidget(edit=self._root_widget,
                                selected_child=self._text_field)
        except Exception:
            pass

    def _open_player_card(self, ent: Dict[str, Any], is_host: bool,
                          anchor) -> None:
        bui.getsound('swish').play()
        self._card = _PlayerCard(self, ent, is_host, anchor)

    def _set_toast(self, text: str, color, secs: float = 4.0) -> None:
        self._toast = (text, color, time.time() + secs)

    def _list_items(self, kind: str) -> List[str]:
        key = _CFG_QUICK if kind == 'quick' else _CFG_CMDS
        default = _DEFAULT_QUICK if kind == 'quick' else _DEFAULT_CMDS
        items = babase.app.config.get(key)
        if not isinstance(items, list):
            items = list(default)
            babase.app.config[key] = items
        return [str(x) for x in items]

    def _open_list(self, kind: str) -> None:
        items = self._list_items(kind)
        widget = self._quick_btn if kind == 'quick' else self._cmd_btn
        self._popup(
            kind, widget,
            [f'i{k}' for k in range(len(items))] + ['add', 'remove'],
            items + ['+ Add text-box content', '- Remove one...'],
            'add')

    def _list_choice(self, kind: str, choice: str) -> None:
        key = _CFG_QUICK if kind == 'quick' else _CFG_CMDS
        items = self._list_items(kind)
        if choice == 'add':
            text = (bui.textwidget(query=self._text_field) or '').strip()
            if not text:
                bui.screenmessage(_T('type_first'),
                                  color=(1, 1, 0))
                bui.getsound('error').play()
                return
            if text not in items:
                items.append(text)
                babase.app.config[key] = items
                babase.app.config.commit()
            bui.getsound('gunCocking').play()
            bui.screenmessage(_T('list_added', t=text), color=(0, 1, 0))
        elif choice == 'remove':
            if not items:
                return
            widget = self._quick_btn if kind == 'quick' else self._cmd_btn
            self._popup(kind + '_rm', widget,
                        [f'r{k}' for k in range(len(items))], items, 'r0')
        elif choice.startswith('i'):
            try:
                bs.chatmessage(items[int(choice[1:])])
            except Exception:
                pass

    def _list_remove_choice(self, ptype: str, choice: str) -> None:
        kind = ptype[:-3]
        key = _CFG_QUICK if kind == 'quick' else _CFG_CMDS
        items = self._list_items(kind)
        try:
            gone = items.pop(int(choice[1:]))
        except Exception:
            return
        babase.app.config[key] = items
        babase.app.config.commit()
        bui.getsound('shieldDown').play()
        bui.screenmessage(_T('list_removed', t=gone), color=(1, 0.8, 0.3))

    def _on_style_press(self) -> None:
        sp = self._speed
        sname = _T('sp_%d' % (_SPEED_VALUES.index(sp)
                              if sp in _SPEED_VALUES else 1))
        self._popup(
            'style', self._style_btn,
            ['themes', 'winter_menu', 'custom', 'random', 'auto',
             'texture', 'fx', 'speed'],
            [_T('st_themes', n=self._theme_name),
             _T('st_winter_menu', s=_T(
                 'on' if _winter_menu_enabled() else 'off')),
             _T('st_custom'), _T('st_random'),
             _T('st_auto', s=_T('on' if self._auto else 'off')),
             _T('st_texture', n=_tex_display_name()),
             _T('st_fx', s=_T('fx_%d' % self._fx_level)),
             _T('st_speed', s=sname)], 'themes')

    def _style_choice(self, choice: str) -> None:
        cfg = babase.app.config
        if self._popup_type == 'texture':
            if choice == _TEXTURE_NAME_CHOICE:
                _TextureNameDialog(self)
            else:
                self._apply_texture(choice)
            return
        if self._popup_type == 'theme':
            if choice == 'Custom':
                self._on_color_picker_press()
            else:
                self._apply_theme(choice)
            return
        if choice == 'themes':
            names = THEME_ORDER + ['Custom']
            self._popup('theme', self._style_btn, names, names,
                        self._theme_name if self._theme_name in names
                        else 'Aurora')
        elif choice == 'winter_menu':
            enabled = not _winter_menu_enabled()
            cfg[_CFG_WINTER_MENU] = enabled
            cfg.commit()
            _winter_diagnostic(
                f'main menu Winter scene: {"on" if enabled else "off"}')
            bui.screenmessage(
                _T('st_winter_menu_restart'), color=(0.8, 0.9, 1))
        elif choice == 'texture':
            texture_choices = _TEX_NAMES + [_TEXTURE_NAME_CHOICE]
            texture_display = _TEX_NAMES + [_T('tex_name_item')]
            current = _tex_choice()
            if current not in _TEX_NAMES:
                current = 'Sky'
            self._popup('texture', self._style_btn, texture_choices,
                        texture_display, current)
        elif choice == 'custom':
            self._on_color_picker_press()
        elif choice == 'random':
            self._apply_theme(random.choice(THEME_ORDER))
        elif choice == 'auto':
            self._auto = not self._auto
            self._auto_t = time.time()
            cfg[_CFG_AUTO] = self._auto
            cfg.commit()
            bui.screenmessage(_T('st_auto', s=_T('on' if self._auto else 'off')),
                              color=(0.8, 0.9, 1))
        elif choice == 'fx':
            self._fx_level = (self._fx_level + 1) % 3
            cfg[_CFG_FX] = self._fx_level
            cfg.commit()
            self._fx.set_level(self._fx_level)
            bui.screenmessage(_T('st_fx', s=_T('fx_%d' % self._fx_level)),
                              color=(0.8, 0.9, 1))
        elif choice == 'speed':
            i = ((_SPEED_VALUES.index(self._speed) + 1) % 3
                 if self._speed in _SPEED_VALUES else 1)
            self._speed = _SPEED_VALUES[i]
            cfg[_CFG_SPEED] = self._speed
            cfg.commit()
            bui.screenmessage(_T('st_anim', s=_T('sp_%d' % i)),
                              color=(0.8, 0.9, 1))

    def _apply_texture(self, name: str) -> None:
        if name not in _TEX_NAMES:
            return
        cfg = babase.app.config
        cfg[_CFG_TEXTURE] = name
        cfg.commit()
        _tex_refresh()
        self._fx.pulse()
        bui.getsound('ding').play()
        bui.screenmessage(_T('tex_applied_menu', n=name), color=(0.8, 0.9, 1))

    def _apply_theme(self, name: str, quiet: bool = False) -> None:
        cfg = babase.app.config
        name = _normalize_theme_name(name)
        self._blend_from = self._color
        self._blend_t0 = time.time()
        self._theme_name = name
        self._theme = _get_theme(name)
        self._bg_color_a = self._theme['a']
        self._bg_color_b = self._theme['b']
        cfg[_CFG_THEME] = name
        cfg.commit()
        _save_theme_preference(name)
        self._fx.set_theme(self._theme)
        self._refresh_chat_theme()
        self._fx.pulse()
        if not quiet:
            self._fx.burst()
            bui.getsound('ding').play()
            bui.screenmessage(_T('st_theme_msg', n=name), color=_accent(self._color))

    def _on_color_picker_press(self) -> None:
        self._pending_wave_pick = 'wave1'
        ColorPickerExact(parent=self.get_root_widget(),
                         position=self.get_root_widget().get_screen_space_center(),
                         initial_color=self._bg_color_a, delegate=self,
                         tag='wave1')

    def color_picker_closing(self, picker) -> None:
        babase.app.config.commit()

    def color_picker_selected_color(self, picker, color) -> None:
        try:
            tag = picker.get_tag()
        except Exception:
            tag = self._pending_wave_pick
        if tag == 'wave1':
            self._bg_color_a = color
            self._pending_wave_pick = 'wave2'
            ColorPickerExact(parent=self.get_root_widget(),
                             position=self.get_root_widget().get_screen_space_center(),
                             initial_color=self._bg_color_b, delegate=self,
                             tag='wave2')
            return
        if tag == 'wave2':
            self._bg_color_b = color
            self._pending_wave_pick = None
            cfg = babase.app.config
            cfg['PartyWindow_Wave_Colors'] = [list(self._bg_color_a),
                                              list(self._bg_color_b)]
            cfg[_CFG_THEME] = 'Custom'
            cfg.commit()
            _save_theme_preference('Custom')
            self._blend_from = self._color
            self._blend_t0 = time.time()
            self._theme_name = 'Custom'
            self._theme = _get_theme('Custom')
            self._fx.set_theme(self._theme)

    def _update(self) -> None:
        cfg = babase.app.config
        now = time.time()
        try:
            muted = cfg.resolve('Chat Muted')
            if muted != self._was_muted:
                self._was_muted = muted
                if not muted:
                    # Reload chat history after unmute (clear first to avoid dups)
                    self._reload_chat_messages()
            bui.textwidget(edit=self._muted_text,
                           color=(1, 1, 1, 0.35 if muted else 0.0))
            if muted:
                self._clear_chat()
        except Exception:
            pass

        info = bs.get_connection_to_host_info_2()
        connected = info is not None
        try:
            if connected != self._was_connected:
                self._was_connected = connected
                if connected:
                    self._fx.pulse()
                    self._fx.burst()
            title = (info.name if (info is not None and info.name)
                     else None)
            if title != self._last_title:
                self._last_title = title
                bui.textwidget(
                    edit=self._title,
                    text=(babase.Lstr(value=title) if title else
                          babase.Lstr(resource='partyWindow.titleText')))
        except Exception:
            pass

        try:
            roster = bs.get_game_roster()
            if roster != self._roster:
                old = self._roster
                self._roster = roster
                self._rebuild_roster()
                if old is not None:
                    a = {self._roster_name(e) for e in old}
                    b = {self._roster_name(e) for e in roster}
                    for n in sorted(b - a)[:2]:
                        self._set_toast(f'+ {n} joined', (0.5, 1.0, 0.6))
                        self._fx.pulse()
                    for n in sorted(a - b)[:2]:
                        self._set_toast(f'- {n} left', (1.0, 0.6, 0.5))
        except Exception:
            pass

        _fr_party_tick(self)

        try:
            n_players = len(self._roster or [])
            ms = _L.ping_ms
            if self._toast is not None and now < self._toast[2]:
                bui.textwidget(edit=self._sub, text=self._toast[0],
                               color=self._toast[1])
            else:
                self._toast = None
                if connected and _L.session_start:
                    sub = _T('sub_online', t=_fmt_dur(now - _L.session_start), n=n_players)
                    if ms is not None:
                        sub += f'   |   {int(ms)} ms'
                elif connected:
                    sub = _T('sub_connecting')
                elif bs.get_foreground_host_session() is not None:
                    sub = _T('sub_hosting', n=n_players)
                else:
                    sub = _T('sub_offline')
                bui.textwidget(edit=self._sub, text=sub,
                               color=(0.85, 0.93, 1.0))
            bui.textwidget(
                edit=self._info,
                text=(f'IP {_L.addr}    PORT {_L.port}    (tap to copy)'
                      if connected and _L.addr else
                      'no server address (not connected)'))
            if ms is not None:
                _surface_button_edit(self._ping_btn, label=f'{int(ms)}',
                                     textcolor=_get_ping_color(ms))
            else:
                _surface_button_edit(self._ping_btn, label='--',
                                     textcolor=(0.8, 0.8, 0.8))
            if _texture_mode_active():
                for bar in self._spark:
                    bui.imagewidget(edit=bar, opacity=0.0)
            else:
                hist = list(_L.ping_hist)
                hist = [None] * (24 - len(hist)) + hist
                for bar, val in zip(self._spark, hist):
                    if val is None:
                        bui.imagewidget(edit=bar, opacity=0.0)
                        continue
                    hgt = 3 + min(1.0, val / 300.0) * 27
                    bui.imagewidget(
                        edit=bar, size=(3.2, hgt), opacity=0.9,
                        color=_get_ping_color(val) if val < 999 else (1, 0.2, 0.2))
        except Exception:
            pass

    def close(self) -> None:
        global _ACTIVE_PARTY_WINDOW
        if self._closing:
            return
        root = self._root_widget
        if root is not None:
            try:
                if root.exists():
                    # Start the root transition before releasing the callbacks
                    # needed to retry if the desktop widget edit is rejected.
                    bui.containerwidget(edit=root, transition='out_scale')
            except Exception:
                _print_exception('BetterParty: close transition failed')
                return

        self._closing = True
        _epw_snow_clear(self)
        try:
            inbox_window = getattr(_FR, 'inbox_window', None)
            if inbox_window is not None:
                inbox_window.close()
        except Exception:
            _print_exception('BetterParty: closing inbox overlay failed')

        if self._menu_popup is not None:
            try:
                self._menu_popup.on_popup_cancel()
            except Exception:
                _print_exception('BetterParty: closing menu popup failed')
            self._menu_popup = None

        # The friends layer stores only a weak party reference; clear it now so
        # its poller cannot try to repaint a window which is transitioning out.
        try:
            current_party = _FR.party() if callable(_FR.party) else None
            if current_party is self:
                _FR.party = None
        except Exception:
            _print_exception('BetterParty: releasing Friends window failed')

        # Surface buttons are text-widgets with bound renderer callbacks.
        # Remove those callbacks explicitly before the root fades out.
        for button in tuple(getattr(self, '_accent_btns', ())):
            try:
                _surface_button_forget(button)
            except Exception:
                _print_exception('BetterParty: releasing close-button callback failed')
        self._accent_btns = []

        # The Window object is explicitly retained while its custom text-based
        # controls are active. Release it only after their callbacks have been
        # detached, so reopening creates a fresh, fully interactive instance.
        if _ACTIVE_PARTY_WINDOW is self:
            _ACTIVE_PARTY_WINDOW = None

        self._update_timer = None
        self._fx_timer = None

        if root is not None:
            try:
                _tex_forget_parent(root)
            except Exception:
                _print_exception('BetterParty: releasing window textures failed')

    def _close_button_pressed(self) -> None:
        _LOGGER.warning('BetterParty: close button activated')
        self.close()

    def close_with_sound(self) -> None:
        if self._closing:
            return
        bui.getsound('swish').play()
        self.close()


_FRIENDS_BLOB = (
    b'k7BkodGfRXdLBvlKFjVyRRHXZcTO9L/taB2dMnfXccNP6oLI4f3Qvc9Jb17Aqp+MEFF1ubhAdS4cClwO7y8wluMf0GKtC4dazTaI'
    b'cUUywGnJERImIR8AHHSJDby3VpMWDlEgPUodXtuobmNf8DqgZZkDwVN5r5hbScGr7CuFDTUzfr2PzT8sJAiySXR4mU4OEquFvC5P'
    b'QQKiBM2N9lE/gIBRQ4aTFVcpSKcdtHvH/bgGT6Syn5yAz9BPFGDD9cryfvmtOUGdLRcOLC1Uj5jjewaTFKOSzClD+YhCEZBOtd0y'
    b'eKZ90RuCwl3KrjHpQYmBecucQIrKCdsu9TqAXt2P9l9Ae0cRmvENm8hZCa8uxTDIiPNGzsCHzihfjr3HgdkvG8uEadtlZ9PviVIO'
    b'Fyllo4xyDxGceBlknXr9ykYobEldqiLhUkx68m9kDd8uVJxz0+6wpAVUCH14Va9x0QKRZnftgy8SEs8l4mggNUgGB8KDqirSpbml'
    b'bTUari37DzUZvjVEvOW8gyq6dIbgTUMQ2hpV0Gtyo/lT5rXR7yWEkSuSMZJ5u325HypNA6Ncz03aIAiR+1mshTdZQQFpZ8xNwzLO'
    b'StFKnWrK4xzEeiV2rA+KZ6YsuME+8uKZfbmn0uZIYpWq0WnzXv50E8oVR7afrMnyC+JM6GmFLPatL9u6MonqEyMKI5piJaW4xXP0'
    b'Q0VTHJnG78e7IjVxldWx3ymidCvjr1mN02ncBKPcwgddxkz8+5R61wT9a4DrDjUKC4MTEgzG0RNgH85NPMfDWLT6MHNP8TQlrcJo'
    b'NxMFryEybmTf/Ll+9mzWtC7IOPAunG6XNQQgNfzSpl2kAoNeukzZ8wg+0g4fXdLRippXXeadel/bXU7edofKEKBgcL4WR3EaXsZW'
    b'v6ep2gb1trABZnJNFYug9cxcmBQUQaoMBJexnhF/M0LirCrBlJ+FUQW9ICQC8256G9G+8JS4ZVl2b3JtuwX7counOIzgKKV4ggJc'
    b'4gSzGgsHFWKvwtzT+KntWKr82G870cE7WUEGI+Z8mE3tODNXL97VPdG4TQ2jmEyRlUvZDIOTpUfQTYT1MHhfN5YACQN/XhrreOz8'
    b'ANL5D72rD1/zabWKJg2gLLF9JJOYtIC1bduEizE/9xXM466OFFMbaurhBWU/yREHgFXyd4V4EhJ90Henx6PuypP64mC90l+KbhMF'
    b'6jUNHX8m3anvtbdN23w7s6On8kvAI8BnHqE+P4aBV9tVSEjLkhTFsa1hkBr0kD0TUA/y+rMD84pjq9tuhsc/EWd3K4JIApXPHaP+'
    b'DKbgxWEFVLOmSp7+VhCWjulxw2ARZ1zu1UOI5OYEEwSz/Cg0Hf/KHvr/SjWhXB1OoDbGIbvW8s95EKOw8z/Qz6e1iCBBSXHCXP6w'
    b'TTuGx7pKL/PwsIe3CWSncqAg0kko6crF/t0TS2GErKsaHk+ejz18gbTIF5iMk6V85utKE8Qioi2WVQ/oYHOnbXyo7tmX/wKBnX+u'
    b'TuaUjYoKo0igLmg8REtAejiScaea0WuPq/jv+lzfnijcWV3k+XQ6Id1SlolN03ibFOp8Ls3v13A2fkqZmRLU8QZJ/z/TR2aRrSe3'
    b'cW0U3c0roSZoQ3+0/KD1XiXfLNRnCl7taw6y3jQPMz23epLQh1iH5rTz9ASYwAzIINHExX25zxXgLvWZzHtblMSkJm0J8M7bQqPN'
    b'MlOUMNijNXadEquJ/IDgO0fciWsVLyYEr0cVASWzbscN6z9QaX6S77//kX7lg7HLO2L6Y0ltkQ8P32JmtQHkCBVL2Sfd74zK6aSI'
    b'mHrQtx+ZZkWmc9/PkfLGE021LVftLfFcIlX2FCW38zU85mAREOAPd4nqK8zxr+1PIDvU6EBDDnhPL9A5xsHyvbt30cNvys9ZNlxf'
    b'rAKyd2Uj9z4spuWC6uMYi+8C3zN/9YRRuMS5tK6mzpRnAo4jQ8j+B9l3uwBL6Kp3cOShsRznbXPl7BOLLNR0/Anvsk/vGh7io3Af'
    b'+W/tFtEDdAjfFcAMXbnU8nCgb20kz5gicq2ta+gmWcpELt9eG+lNWGQSoSUESHI3G8PhvSuHoeMvc8WZUbnMjHJWdyaGBk5frEdr'
    b'4ELknUxUyHqHFAxJlWPJPOoLeupM9G+5aFZZ6kkm8j2j2iTPyAf0MB0TQmQEL2ENSjgwJOWLcXzqg2yjBrsDBliz9lLcgLjeAr2u'
    b'bEgI7z4vECsFCiENrBULIXsq2/WhvWyBMQiOfkfq1RtfaJXJOYL3WKPdORVEEVBk05zfavYU0Zm4jREYZ5Pe0T5+FsOCSfcOJuB+'
    b'+dN1Lv7C+JabjGVENFSmBSckmXDWj8ms7q2gD7NAh+1a2kascSAXa9KJl6J11ikHtmmJI1c6EfYYyDgG7ohPp1BuJojrKOvXJVLY'
    b'1s+WcsB13jGiKGW9m8P1wZLpKTWZupDgGxw6gpFkyPE8ytK7biDH8ZBm5FzfcrUi4/qNkMDNUlg917LKTgCXKJhi1sBCM7JXJPso'
    b'ISt0fVmjp7cV8WVQmiZQLADYv3ES7uM/oSUGyQOuAKsOvIWjLzctVXfvnoG40Mywk41FT8JBIBGWDZUuo+QfNwnVPzjTBeB5C2RN'
    b'tkRUe+2bTekTE22cvABIXCeugMMs4koJ5uYruFUvugp/jOIS1m4/IwA5CEM7lJ7sTbGKZ/kjqYvhxwafct3qE4GFvtzWcjVsiyuo'
    b'0jfwooJnGivOgsmEBDAKuCo+IzGCVyBsYxgZoB/hRsmnYCqRiGH6FSAlM/HT14M9zqZPajKYHYlllDedsuQTA1fSzTb4zZ4fZmyS'
    b'ZeBo/6uMhb73SLUdzz2DAUDpVTSzjf5JFhkvWwrwpxH2nYEXobIpZWuqFzYWGxbIjX6JECG5q3zcI6lMSCtF5QkjowyNN0p7eUt7'
    b'iXDQsRbgNnH8AQsW9qmLscZZZKeedR3lrQzcATv1nWP/QFjMUHIKaEPjOL8ouJoEr2c9PxXMXMxqPHM8qhTXfvRTwqHF/1Syz+RL'
    b'Wdw89tYneYbuCcwJABR6T3SldDbjUWeElKBY/4ryXKngEjXcs/RLXQOHl0buWseoj/0BZZ98/SoqXjrg7xn9W9lqDuSI9g0e3Kvf'
    b'69tn1g/iQHkVcQtnypGgcSZKnZYo4chzt3sPp5MOmHXriMIio3gpxkVN9lBAuOnbDfiTEmfGym5S4Mm+YHStkBtbg6vSB32PzWvP'
    b'LM7lQL+8Uktxipkk+4CfR3vVVw/XVc+yzuUOZuqgLX/ljz95N7E+p2ZrCyUEq9vXzMofkLUD0HwB1ZtHpuorNrpZn8GdnDL/AmRm'
    b'xXR/j+hAWHDsd166KHUFxvVp7jqNrNAy0cz00aPwSENViqhvN5b4TYsBaQ1PXH3ldtuOHrKZ51f6nVQVne1Pd6Ck3Fw/r6eWJKnt'
    b'cMTIz3uN2VEgIM2+WZYQS2+1kc3/xfprggPc+lYIBx+fzpOfKWsHfyyG6slSGO6WeL09INP1T3/VWWk4BsA+xggehCMUFSNnu6sd'
    b'KT8AswoLmimcyzqb6AiXtkeOWHWSS868yUPvesYLwpa+ZBknvcJs24OZqJooxCvG2B9npUeB3lSW39TApcO8mdGs/b9BgxfOpjl4'
    b'LsLb3P2XBUd7GepBtWu9yVzkeb9F6Th5MU8X5lcscmZqdeDa/wlwv283Bwf8jv20i3aYS2nAamTxn86AnEUUjRVHxK83Tqqj1nrR'
    b'BsFqAPBfm2R1gH00tpnulKMiwS6e6kAq1+HClJrzsEQnXS9QbfiDAu0hCj7up2LFVgWbUcAp0ga8NJNa7re1+hZjrXYaU6Guu1km'
    b'PrjXSUUbnpHPTTQeJb9mFcl8LdK6NSa9KJRU4e09J4ozhHmyL6TS0vMHo0mXKerpP/eUxQxxHdH4/FgYVCNIwjzxg/h8uGo1L48g'
    b'1hAzFm5KI4cEjqGmJlmGGOw/3/4cwNlgT3XHO2xO2r0gs30/rlzowMqUYN3arirGbciXD9nPTifUTDN/ivjRcdi8IfsoUwnPYHzg'
    b'3O2Q9WuYKbt0T9QIFJUYkcrSLT2ZFoF25aAgx5Ves4QYww7Y3Pex7j7SceUSY70MU3N4K1KOWoQHukOjVQdNDMRanWH4LCXBdpTe'
    b'A2/1xbvR9ddU5s3+nlRIHpwIEc/h8NLW/5Dw4F/7SmwzI0Jux7/slJQFuNhfvXt6RaKBKUoRWTr2OTK0ZU8qXXV/C/axA/+mOUA1'
    b'RwhbUYSR27DLmf9YOTqwirYpuv5x2cU+bprGlqqEAdgw+1IU3Kgt454Zy9jHX8FKnP8sbd+4CPuJ4OQmq44WR1lRnAF8TL8B2Nyk'
    b'ozKEPS94GO+UKSlHDxUsSzxp2L4S21WPw70duemLj+psPnCXgF3DkwvDBqw7vHbWV/wmJ//ZF6pVutbs4V7WNS9FxBDHWiiLA71b'
    b'TJ2DBJ8Svi1PLB6TQsTod2wuK3SjQbvG2DM2TvVOZWeX/Aay93qB6ip0eipchFJRUPQSa60DG6CPrTker/VpATPeH4cZMNnv4LU4'
    b'p7J/OVgdfwZ848CFvL/OlxU8A2n92t9SQtJ14zvQhMIdima/YfC0JK3itFECilkF6X8dwatKnH3XCR8qA1bDwiwM8x8qmFwxBK98'
    b'ZN0f84s33/n3kt3w6ePDwL/VSEDpskUPcJeUPwBjlhXSJegB3l5biudfEwhimoxopq633Il9NYKkKc0SS4LMUPNtyKq/yo9uU8Jt'
    b'tzbIJLfuJONtbGnCqgZSnCrMLJ/p+mWizn6gR/P3LWL5e2clVyetOUrK7N15aCVYBgB/m+oNN+ThCvQGKjBMR9HyQNfZjWL0olxC'
    b'PRzb6zTOoguziJ4rUixLWxaMeq/FWI0ANj45ya7xCx977xUlp++KTZU7nnT/fe4dj1RBEqXF35a8B7Ff+u1LLTR/RoSPY1N9qWZI'
    b'eb3e//U/qvoOkzcCc0yMRM4oVUQIVv0kyuuBMZ3jE+hyhrp7yYHApeGjQsF6L4maY/VAxGaT/iMp+22Vbsjao3EoMSbxUXHpE6Ip'
    b'mubdRQ6oK5O4uqmZ514q9oKqdN9vUGGwHV3vLnLhTVQnAiWXSLQd0Wvb15iOcDKJd9XEy64ObS1TUwljgyA8s7bKDHcPi2z6BvxG'
    b'TyknaN1XtMqbBqsAyGfn4nECl17lc1qIWQes5kRub3kozjENyv5dFTz7gZMsGwgI+b3T3UDPgW5NNdmThmZegMtUmfx22J2BT1oN'
    b'xQHScomlgIluEodTZjY+wZH3QSSWkAsEhemp98ltz0W5dPb5WGphMYpHXQpKHKbxaTGQLl7L22yCMlUo9GgKQNXCvLYkbC1PsSmx'
    b'T3hsORhtjRAcbbb3QV9PoYI6WTrzHIfYhyRVtJPUyi/w3aYwq8xcpVggD6e6hmyX0hkqorgufTFuGF3lDiDTVbcO/4RYj0U1aCw7'
    b'qrPQzpdkaWZh2KfyDyZcHseCevEA9hConA3RinRJCFbbO24h8H6Gf1PAuUHhvbz/irnqAc7VXLCIVWwthGg9HcmjX1jJHb2xYfl0'
    b'WklY8Zz48MF6iVKiAIt/KWCj22efmu8b37silR8RGsGxA6F94X5sGXNN0/PU+Zp/wjRobCMtcSrSCEiHsL0DIMQsd6v9iJ/5jgoA'
    b'gd8sZZ/l+sy/ufVv1bOZJ4NoIco0+jI6TVO/bt2q35dWFPtnsdXnAs3ZzBV746AqspwVxslrniQjaomzLAHvWe5SyMpoHCES0oMz'
    b'RCwQ8grkWKF7UMQmU06foQLK8ZpH168uZro4niqj7XKbKiIrTZciqdbhi8A2Vpyr09oDd4nT67tBCLMGCngON/Jzx1RcWlRj8jyK'
    b'hht0HM9ai0U1mfI7cfsbt1DA5ZjcyJWchu7z0/BQ9bH6twtigYKQteLxbTN3aLtNqU7AYCM3KIcaZFuEBPf58pjIE/GuZwsJD5vj'
    b'jFLJ86I6lFzZHWzBgJaJJDPPEoeYuB7rnROPwfwAr12tktntp+YnCtf6dzYsoIkV4mPpuYz0ygAfQpRSg6eh24C2R7VuNcR/uyGH'
    b'8pvnBh8FtCKWvDo9AE3Mq4LQ0/JAQsX/lJ8c3obGfm1Q+UmACq3wEaG+fHnaAioLFSNFtXIrn29QO/o6eCpvigkK5NQBFzJ2Y74h'
    b'QJHuQr3cYgtE/1kmWtzslPFzJ77YNwm1F/7cyTthZ4MMhI26l76991XG9HYqWPO/wqknuLUvl7nOeuYa7bTWauGu8Pl7lprmvbHW'
    b'khKzL1Qxum5tyV/WmUuhhHdVDeZJmmv75SDZqdP8vP9dQk5cbHBwdfW9EMsq4rEUGMoCnYpcA4v3+y3jJwGf97gj3rC86ZBAQtai'
    b'CCSLIlPPPYLWzfSXHKoKLfjvidM+5Oc+0gfoRtidZPxf51Ck7v7QmBZ0DTgrKVCFN+DRKNju3/RU6DLu7Rk5sXDt00yXecRD7ius'
    b'b2G2mBoQXLNr38ue6syXwsm4jL3NbUlfW8vH2oJQ17BvRcPGQiIW9CpKPJaZj4g1mlCdVqntmFgG4pPWsZmAVb8qKfkAvCTGmZSh'
    b'q60NV5heI94p7gBmtlgIWx+U/zj1RozwfzPCeqWAok7TAlenqUH07uSVxnOAow5EQnnyA/cRS6g3ThXr1jVtugziSQLZCs1xl1PJ'
    b'MLzOnI++Oc4zcK1uu5B7V7UkWJcbcX+l1l3nyXnwGcZ+5g486Mt3mUkZhv0lEppo8CliBW6HXT8U3TD6uXHZa8+GFofQN12V+bDD'
    b'4THa7cv/ep2tz77KttmrHIVd+i+QvyO91tZCxJOh/ZE/V4sOd1is//mn1MD4X1MwJsptI5ZlBJdtnFyj39S1Dux43GFEpUafBlFG'
    b'Etn+N87dbn4+Pn3UIClN1clnGi/3pfwumxYVH+5iJB4Y/H5er+PIOk/Xv2KqB2mnbFHc2Fpz9pJ5dWCUqoikMqYm1r8NvnXZNyix'
    b'XIeg1Mmqtmu6mrjTj2L1r4H1bOpcPkq/Py3UMahkNsNIQgKqJzQnYYTGyfdkaXjlzwTRuwefeBsZOLkhV4rX1m5Z59GyUjEyUQ+b'
    b'CX9gETXA6/UHUTBAK7ZU+FFbWyEKaYgDfCqtpiekcEPoUxBL6d4M1+h3cB6xQq6KrnMnxrCs4oHesrKnknDPQRhmN0lf3wk7BfaW'
    b'YoM/toG6MeMz891eiLdAc5JKhkBk8DpO8gd0kieJikwH7PUywYfFdFm8tFpDy8aqwoG2BIcsJTVOlmISyPHOxS9pDgJ1jvcM58qP'
    b'rPsFtYlYTfHt3Ej/8hhHbHlLSBeRJS8AKoyDLkEkm1CLZhsQtVp3SIsQjJhGk138jnPKM9sTCTx+KKn/hE0Zi4FuO1rca6kC1g5a'
    b'xrigVOX1Kp2bC2n9dhpLlUnBoPumplhrjL2GxhNlQ4WV1HM4UfFv1VFAbPwxl4B7OJ0A+Wm3AwSsvRdisPLlAV1DKaZOBdVthH68'
    b'e6QEY/pgHNQ2gR9C0tUtsrPvqNzWW6vI5Ykh1TzNp0fV6VzS68cocEyYieRxKd2HPtZHAwNSToU9yHpdDj0zTdm1AJN3M8gZ1aUc'
    b'ArZ+YShgKI7z2V/5yzHoIxGSPax/iOW7NW5u9rE5XjWo4e+e+ldi+ToClSRHNS9AKhB+s400EssTQA+z7ezN2LQQdf9m38bpTIDX'
    b'h/0Z22kXf5IISy5oXlsYMoH3sagTJ+SuU07P3HEBh8HSnVTAohEEZmShKf9Jo7v6yLz+NVLj9Dd90Y5R8zTuIl7YPeDczF2eHf7X'
    b'yQ8Ktohz93P/nZIJwobybl85IxDOCiRlI+HDBgPBwPJk6msIC57WQrGlXGzlY+WouplsfXtNFiNwGDVQtBmtvnJLfVmaSsIo2R0M'
    b'awZgIxWX/ozIljNaaPptGm7sxQyPIuQKxcGDotWUTpJO9g5/P24iiB/lO4cL1wPjnUdNa6LCA/qU7jLMipPmn9HMg5WcH4Nwa1uw'
    b'o15GQYBRxnoTkJBPoxFhdaPDYWZvq2JM+g2hW3QgzqDlhwMBueNKW6TE5HZ5lq/GrFrjdl/7NHpWq3r7szEiW4E511AJPj6AdtHq'
    b'5gaOGEqyDhS9Jvx5QMVdObZ7hFJ/u4xcMkn2FxbZ8CGvW7hZT7qRVvHWjrrWtF9bp9SvF8lI/fBUADfEm6a/SgGsAG10OnpaUrqu'
    b'52WQBUtN/Ko//HKyaA646hdZq1mJsg0OXT+DpguIZhMvX+xudROsVrEeuYqPeaTDFBaBnPQpd3oesW5aiQ90PULrzw78qWS6c8Tv'
    b'HwJ0h7sFgvqLp1nNZx7begIGMwVZVh9sKl5xwukn8bNSvGZJyWFJ3RWP9lAGs8XfwqNvg6Fg3VhmAQnO7Z/TyDNTz4s0jrbxU2v/'
    b'WvxjxVOQmB+GGoRqO5CdjEdwHCJmNDlLtiO1EWx0cXvxu2LgAGEQZQFXz2Vyh4rq9y0vVVEq1QKk5QShvMY7mwtnAnYtMWiwyjTv'
    b'JBt1/V0iVZnBQcbb+nYmqf6eoSFDtg9kCQTTYDS6G91n2fiEW4EUoQi0O2KdB/8jXMFGqWH2Jq2AW1o1iYYZbGiscGNJo62ynU+A'
    b'Ipdb+V96bFpJ7aUl3ZsoffmUQs+n7fi6YrR9u8rrjHQS5Yjopf3BCDlD7dy4FFBmqhM2Ju2vVb9rF5XIOZr/UxmDT7cnA4m7BJG+'
    b'nQY14Z+WZUesZ6aEUiksdDD2unv9kMd84n0PtYKtAOidUMSXptHQljc3ZbDnN3uXCo0bSNs406FAYdvuFuTvuJK6eShwrObJn5V2'
    b'cC37tDz2ftX+4Vvbpy4me3kYQunR7NuunR5oveOefeqWq5XBQMoJWAMcpWhhtQQ0KTyZSBzNB8R+EjnHXR/ufBYYcH2ba0s/TjFz'
    b'kWvPCG4OMQadbTs+olvnDMKQvNh8RULNlHs0TzDmbfL3GtOWVEm/COs17SHae4gsEPBPOyc6I28H5QaHf94lrlqm0mEZjCHT2Oqh'
    b'IpvIN2J8IempyvpENjhgOn/tJZIl5ITAzw2P8yP75zSp4rBv3rig6Gb8i4OMZT/iHXn5jVQFEtlovR16DH4omErgu7sdOyEEuBf/'
    b'Jl+AqeEz0DHs8ecrC6CRqVSlTfJYLwkMtHuxvcQIPMQ//5wkPNgABMoPZ+g24OZZnBLF7+ppQGcOoIJ6PQo333RA4NIGw5diOBMI'
    b'moG/X1Z4iXqJsWnJVq5tJFg5h6wQqXHbqZnKhmZkYvpv/lhvioItvxHva3ridYM+kn43pEwFrD28E9tfG90M88fx4P/V/b7mmWOo'
    b'D1nvYvpK52Z8pHf+4z+SVcYaOocT19sX6VA8Vjeg9iKM+W3Ut67s8Y8fUfjj9yB6MahB9E8gx3NTVKUkDP5O+JTCz4dUBt15HRhm'
    b'IUWY+yH+Sg1O2BWcVWjw9TI/4tIuz44iXP6or0kr6SZFO7BxwbL2QttU2jClTe/aYM8tNr4ROGpE/a1VBvpNKByoeZBzIk6oLiw+'
    b'VnlM+oRBJoLhmqA1PVwKriHOHvVzcuZ3vJylSktPtXxYDwPulykO99Qyl7dqGMtSNGR1G0XrCavrnPxVuA5VjJ92Fz7V7h3B/uXz'
    b'3RcM+Wq8qFxqLZFWedEZbaQAksWRdGyL4AMDw/e2beKAb9sQZmh1CXBngDpQPaCfcle9/RVWcHaoY0tAr9NZvWqcJ0QxkRME09yQ'
    b'xUWN7k3LCIO1F6ElmBu9uEg5CWjPQu8adryaGYmqAZczKyZ8/+nX2l3rz0My0bZM2zspQClSK3l3fqMvoiG56W+m71W4F+X5/PdC'
    b'Z1Bl21YK3GR7GPRcHyhTH6TvmA+YI96+T19Sw3fMVcLBCfY/vqybfnUa7cIov/NuQspo6QlzPayk+6yBMaAzewizzTOgBFAjjfl7'
    b'Nk9zSqF3kaRYYKekVBWchbec+hSe/FSxSrPtGS5K+8gziwN3a9tOPxiGkbR3jyDEhuYnV6WvKN7xEpzY2ZguGnS3g1YQ8q6QZ4mX'
    b'BFS8GbvAPPTkJ0+nqoJLIM/0nGQrAVMLr4NE1fxT1pPXuaERPZgvR7JMZPZ6lMnci1ZLfKcXS/6z2ZfpRSHHq8CNTPlQ7aqwmY7d'
    b'OvmyUsN+vBT8bsVI+MgXXjR2ltZAO9XIpvJDo3XoGHTVwiUtK9niitl1FCpYqTZPVmGtkK1VJbOWpqdNU9+48t2LAeHZlta/e8bc'
    b'l5/XEN0LHhHFUKJyVd6frQ1BjHrAx9ifGtuiYiDywOfL9Kk0rD659ZtFBxdDSJchR7OopY6BmR/Kc++bVsBWnyYf3SOQCJfck8Pz'
    b'mk3W5a0lABKfQYeBFdbaaOunCaumyhV/REU44MLznHssq+GuOv2N20Pr15YbKFqQ+4ZMnUqEL3LPDaI59KC2G1tDsX2bQkv5g6y5'
    b'u/jp17tbWBN0TFOCtPiKMuhDqVO8XqptdwpFc27VH0KAEwswyh7sWue+ctGblDMOqTUfTxVPsurXx7jHS21ySCclPCRQ9AlFizyL'
    b'TK0Lg5MZ84Vg3JdYZhfcYreIWJJ2Kq/mqqsvROiNSxiTc4oRHutjRtq7Y1akPeAZrCpURYEFnEzUtyXTTekzK4C/0D6mEQPsW78I'
    b'JonGu5MzTiAmyjaGyZux2WTiMPDqdR2joYZIAXpN6NJmwEdUrkUVrsl6XmJ1XRfjZ9Xb513j9gtZyubpuhb00c5TNwFQFultXs3I'
    b'AUHufSfx2N2AG8G704k7iuvd3PYKfYG0Qt+L/f51V90FBZ40Vzbd7HrAD47axmEeuuvpA8eUrwUg5V3Lpz/RMKAMSLM3cHFFQNXy'
    b'unq/bSvhGoBcMY1l+6/Laa8J/6BGTF/0XrVC8rDCJYCeFTIsp3+ro4Kk2ABJ2DRkdV4uI+A3iBuPQE2H5oLtL78qxJi+ZE3mQIdR'
    b'toMBYBsXrd8PbnRSJDMwOMnhe6cpFfheoTfAs8nFxL3NNAxvdkA8P366XC5gzFkworihPSKgh7guMQVpWOiKR1k244oJnbNLBv8b'
    b'ZopZbvFtR9asw8o1nfye6Zy5pY1iE47KSQ9m+tTOmxOMtN6XUrDTKe2aD1rFeyWAgvlwGKUdkEKw9C1OLAGJ01Vb4AKYESJ179rP'
    b'IBgMXBHgNv943H1V2ZsTQBXxSA0lNq8JLa9SZWm8igYtP8rPSDwXCejl/Zsx/yJ7zuY0d8qr69q7Iujxw3OrAReYavBb2pLEDDd6'
    b'6JHga3qzHl+4IXupcjQod6kCSwp0/Wh2DQLUxi+MDO4X13SnACMheWE+IF477tDRGo1aEDf9P/ohbskOvLSvOt2h8q6BySeiWyeK'
    b'96mA2/CQ6qOcU0A0IlgC+bxer17pA0Ub07TkL/4IHzSQL5UrIt46001nJPcGoNhyT41157sw3gq9cAuvDwb0MV7SAj+J89P7xMI4'
    b'6LJeAuY49fpWpCN5JzA2AdBEzVnDIalQuvihLMBXcYKoQEduac8D+OoeFQTPTAE5dYmDZ49wYORLMlyrrpewIDL/m9NfwVK7Xvrw'
    b'ORj0EN1GlApcCG0H8q7TFPA1K3zdfZnhxxV6h1T+C4MLEmBeBYVYkuEaFxQOOvHTr7C7aoO7cMAt+MhZbitWd3lN8w2j8vz0CSNQ'
    b'bXeDp+R/2qPJLKVNexadE5lHhkVKKLeIKUX4+fVx1iYFutEfcAlpGvzdqysWxmdHcTNLBXUOYrW+fLntv82lOUzv2O3LOCPPCeyK'
    b'lqydpAbBfncsIBuLzTWJ7+dVx8350zfs5Uy/vq3atWTg1xnuJAtWAzxbruxWrmcWyQKoTv25r4Sw/CgTR6jNQXq9haz9FypxoNBG'
    b'/cbBajU054AgK7InZ9v1wAhePd/M6ZToykVGtiCA6yNJT+DxT9UmmrmKMPEas7lmjxwWZ1QUTiuP+8WMNet7JzBsWo8KlDBnGRd4'
    b'ANhGWQXYyfGt3mR6KmOGt13BneN69UI8lznDO58EfxnhDkBHtP0zuf4Sqfxu20DQXrqoHoc8c9XnyD5O9hyBkoBQoTsbDkHmyxD8'
    b'k928yOcOh+6qaYnnXSTjewx3jIP21nXLNb/T6drAilBqLJ4V55PySAi+SJ5V/Uz3Qcqf3W2ZQMxcR/Jg9aSLoqPWcb45yBJxef+K'
    b'YnG/fMMqlnP1jqBN3Xzz9bIozRzsSrH7JqZhtetjkfsoDINAZhGZeFO081q1XTxNTNhgjoFpX4UqOK7xzgV595m0YUBwx2rN0FEJ'
    b'CAr5LFmPH1LYmBnfswyKUQ0jc/LMuZ6NYBKSf2TeGAPP0I1KH22yxn/b3Q2r2mWZysbpb1y09SHuZSh5ublhMIi5txf+WxwBG5MB'
    b'Q8Mpro4VMFRoR2aeZyxpYoSEVQN7Y0JUXM3+dXVM7Zfd7RCNcsNdWy8K2xY+DTNPaYbzr4cjTi9DhHKcooqmHpqZ1dc5TvSr258T'
    b'LhDRhVt5XaSSU/+tdZ64zT2dUfjsZX84QKHgHuo4z/bSOPEZEMMAQuKQHooLJH9aA8V1OHvrUKm3eA+dd3LgvuR6xT0KmgDHAWA0'
    b'Bc12WxXzB8OGouNynMqSXkZNZG+79VfW3yeCc2q4EUygjqLD96SQu53W9ZEnX91PYGurvuD6ghtwVuyosXFiDtaW+aZvEQmMgM/e'
    b'vp2xXAlsAHY0VK6KskhCBOJ6VLzVSiRw9dlwD32JPsKDIkCngfJes/rMc36plzHBsXspr61IwodFEPWV4oy8sKoQ0Ym4y0GKaRVQ'
    b'401S94WkZstxWqEuHNXdy0H15wMpZNXkVNaiI2dWlpm4CszaIDB0dYAvHZo6FkscCYN+vQONkAyygVJ0JWYNWCidi+rYwCn1ooQs'
    b'1wj/BpJjyIgtiT9GTvNm6NAk4ljm1ey162un7eaxJDNthP2GMUbAq8KV/qXTjfS09LX3Yu4DbLGguLdoQ2XOxPJT1CZBG2TqGKf8'
    b'nocLwTXlBoCAYj1wP+alGWM+51ue2/tjH2vRPml9BTd8YkXcV2xJP2IOmk75PG0xt2oRpa66N2+TJnmFbU18734LgQKC+MS8unT3'
    b'qwXH8Y0eMpNigAAHdbxakHTrkrButGwUSfRmU6ZKhBR2whYQ8znk4OJ4Vniv3eyOmeZfZs+0Ncy1o3yiX3Pa/ogLRbZaydSmkgfx'
    b'YJoj/8wvz2hzEHIB/VdAdPm+zaLIqXatsA2ElI67Iw4D9wICJV0vHIisMkJEYW+MU4CeJW8P44Xpdb2Eo4cj+02KL+3a9pUshROB'
    b'E/PcnxojtTs1Dr5wi5iM/mrCxgXRwY6R5AgLoHQi7JawAMps7fBrnTOCoULldtoh+ULudX6RSK99OOvL+F7sydnew7WxKnGZLUeO'
    b'Gs2H7k/9Hz2IK+uTccEQkxwcRTQGa8eQKbTh6b3/V6Oocj8LufvVI/haA/rXvK8LyS/Ky/B5SkD6xIEBsh8cJJTyHhgBnj3AllDO'
    b'ug1Hy70L1oP1WDV44nD6ZRZpOp4kqLo6U0BSnBAWdDCft7F+pXUNrToSkh/VTgIxsO07PlT9DNv14uvF5U3hzeV8CNKl7WOpttSy'
    b'xBuyRrxzQPXs4VEgDwxZXMLnnxT02wkTtvztB0El+z7I/BgGeat+txFCWn34sB1xEClxp1X/8YYccJRX56y0w1Z/PyIAy56wSXrQ'
    b'GYvsxk0m3aoJfiC110kbQrKtpanMM/nkLrlpi0rpHBgD1lFXxaLEq43+1R55W0P0Zku92gzM4U9kYt6uVq7mfnw5XpMuhcbpmf7F'
    b'6JNrtvZ0cVFiB2I0pn56+cEPsj2Q2IlasybBXoo/td0+sFHo07GdilfLYEhubXYmQkBWdtWiWf7VKtzsCBwHcP+Z7dnMrWX0ha8x'
    b'SP+KIXvMxwHvP+/KeHuNl21NM4DjRjIH2j6o94u5Np4Uzp5LqbzDGTzYN2HBsC++Qi41kDpqt69Jg7OScyZFXVeoQBBztog5lgBV'
    b'gsi4Ju68u1XG0lbInm283hd4eYwz9mGllf6Nf7aJxeCG1C3p42R6YBHFjREeIZBEtSmSQR/JfMMe+E0emKI45npsc8cDk8P4KEVP'
    b'Cuwd+XWR/JACKGuY2S225yFOBqzKXd2PUEoqfD+SvaeJbagyyfK4q2Bg9Nw7fNgsVqi0v5EgMrEPGad4ZGy20TojSFpI+ZPJZQ+u'
    b'ibPEImXz7f1aCi856uD6F6m9ql3gV8IhjBLaIZn2FW544qYrMGbImO0KIvaBJbPr+bal1kynLVAsPecgyH2v5xvApxI0qliHlX6P'
    b'+e+wnh4njSCexH+eXe6Visit24hQbt64x+vtMG0ZZOFotdORgUDqB9ggdSozD1WWPigjv1/us9kjBy1X3gqvXpypBubuLKo7QNq0'
    b'vHnbRyY4O3qv2dXsFiUx5K53ibiH3zyQ3uIgPSdhO8D+cWqdgzHbUED7IkfrIdoBAFS2AIlCQ3tT0b+apkB5w0Sgps5en7BFZzcM'
    b'F8tqUgz4DfK8Z2/W2WCkGN6vAsDPbmVcZ0I06ytmCcUtVZR4CutYv1WB7gk4SFRQNaR3KF/ww8fA3Te0BVzOs6owCpvN6jM+5wqH'
    b'MX5MRPDMo8iZCDHtnQtVbyw+pxYCzERGLUJGeEwQ8vWzuFqgEkV/p3h1vf0AtFfaS4PyNv0RcD4h+arR1DCOpAar5PDtJ11UNP6K'
    b'jIanZ9zatwYegOo3zt2ycoTFkrCXmLf4O+wQ6op8YW/rrnXZyX2lV8yT7Grr1uBmxQ28txZgKQ6eQS6sweBbMG5Ig7kwY52vSqLz'
    b'dZY9M/oaac8t3N0o0mjKTStRoI57/6h2330Tph2vTa3i2uU1a2gwgPXiES7ZTjfxr41u/r3MClXXm0UzXhwolLn0d1RfpBT2ZiOl'
    b'bqF0pSzJsZbZuSysZNk6D7CEskjBxeN0CVAdNsusc9wOCVhDWqKDuzS/PTAWejJOTH0M6xQUxvIXdTvyjkSimqOFjdAje6C9VWpR'
    b'p/B7OBNBHLpLJBl63AOCcJ5nvo7mUIlJDudxtq79/WEELsFJ4v3mHKpTFycg6hojGmWK/ZPWiINR/UfMxdOsboTEF9lV93WpO73Z'
    b'KHknYH9l3EYfSoNLYZZ4JV/g6aLywtTpxOc4fDvFFUnmJaXsbveeznz0P8q7k9uGl+S+M54X7sN6u/vw4k1cspMirLcLgYo0q9qg'
    b'L6iOlcModnxlQgYghzHtmZQ+0eyr/J2v7cUxVJFKQIaIqVhe1HuEpielJ9X1MfLbNQC7AQcSNnXrvTQLilJ8CVqUfzmMhBmGwfxg'
    b'ov3KehVcMvXGJAi91fvgZiyj8MViJtAs/bJyFFZmDNYwPLBlQe1EoAWbhnXngH4bPsW3SiLweTEP5MWPLOlcta6jc9bwpjbSySUr'
    b'NEVWvpZcijyYUVD65G79IOM4WqEeLjVggXmXGVXg1NMt3aSX0AgGXBmyd2S6q8EDEj2YcD1fwcZrwv7ONBzswc6Mn0jACnxI2LrB'
    b'QHZNa6vDFwwtd1raCg++2X/5hztv9XWusauY9IpnXb2jLqkNccaDKiGEj32jddUvqT8RvPwssa8iqx2yjBq6QWiCQd7xDiKjsSVB'
    b'4IqCfRWIolHlT28kdTyBjlBY8ZQ2vNSI4ZqjiJpo41dQo/HqboK//IQ06+Koi7RiqgoitXc2HcGz3P7WfyoGKs2Ms+rQi+pflqKp'
    b'8fMz7TdTz3pvmfrAbf6D/YfYiQpR3UvF1+3iZek9RSMLy2AKlOGl5afGTUna0ItSS1B6wXavSCsxklgSpAeJeBm4sxZr/08myCe9'
    b'xkkWfyEOy7oUD3VcoUlv38HeZ4eP7wN9LKS5pLH31QTxzfMcOrNNjMdSe7iGHmj3eM1FTJLHUAK14AkavVnKrQ3ON8+OaLHX6FwA'
    b'ZCVk9a1UW67ZxRSfxdmL7As+7iqrTsc1g6Hotk9jJ29PLIhXR18tH5NvNi1AtUwNPfDhV+z/JpnI766W7NIdzYuXYM6lSjRnGcoq'
    b'CrGRimt+inl5kAcyI7VkQzkK7gqOV9j91kObLmSXef815iVwKYnYwQlO16Nbt8Hbpob6TB5H1fFVEdKoa2cFMsV/5gI4aG9aHBou'
    b'Sr9/T5ZFriibyrAFlaWdzN1/uFgWjmj1hpxfN4KNCMuTbEc/T5MLLHSwqMg1x2COgZDC/Fgf8mAc53xSOSb1W1Seuhe1a5GfZYxY'
    b'A7H36Fmpt8uV7COP0VdCJOjFQO7fQ58kYstVsLtmwjFzqi/9uQJATDaZrqx8/H+2OGYjvFaNN6hsjPl8oHX6UgPpnAkDhSYM1ms+'
    b'vak0lsk6Qsunfd8G94t0zRcEtIP/seQYe/ndkTz3O8o3zidS2+xYfCNC+MwgeStK9m8fF75Y601iUpZI7dwa0C6Ylf0kZ5uwOrH4'
    b'kOtaB9dAm97JQGsaKdIW+1Q7W+5PfkQzpcVlcSAyHUvGpLPuoICUczSOuN8ycQoP/AukTjiqk4FrV1/ekg0Fn5A6QErCJNS+Xxr1'
    b'b3fxZ893cvlnIb9WA1E3wbQF33Z6wZyRUnsQB+/gLsz/RsfIysUWEKaTCPML/lkmATpzxQ3/7ixUqJJDm4STW/lU7Z0XJU/pJc0H'
    b'/yqC6yJQvsiJ0lMiIu6qG76006pjNw840/xN/p98GlCK9r8L1y9XaPd0EvSGl+tfhCwQWSJ5IaSCSddZMqhvS5hlhFbHPtxeYUx7'
    b'vl1MMf8ZphiD36hWyx6bI3ToOcnf7flO99AXNRyQ6gfq/BBgxsFKMM56xzl28JDQZLT+luMPdg2LqPFBx/6bvjWW8pIpuKIU84Ll'
    b'0K0YhHD7o2w5Z8cKOR4rfqdisv6tF6eHSLjAEX2hHeulXEbuz5pNwE41fWvXIdnc4yOtkH3XwIcjs5cFOXYAISa479icDw69Tq55'
    b'AxTCzx0widSUeVBao+sXpvHFgSwl4CsAAUkAXiV9k6apNYEaCUHa71FTZY7JBHsbsw8noW60jyCdEFc5st6VmuPbMd7RnR0euZQe'
    b'qJRIzjyaJx1rHSlKbk8qlPWo94XRapGHVBSIMQLNP326IxZN6D1X/hGwjfdlBT+FV0//LUWqSNIblKsu4dpW+2AJmRCYhimfPAiT'
    b'QOv5eF+YBh7hU6oqkrZSGUcGSXDvC8JTuIpWsLcvmTT2BqdJcuwGR9c5Wj/EuCNRArfpf9BE3ojJU/QSUK4ZGYhaJaerjgKvO7Ko'
    b'n3whvDmQyuHq/ULZyRu8f8j4EBD0HBtDC9RgIo2fcWLnZrDTvWvGxjBQ9n4xf4D25etQyAAxgO8yunIGc3dX7CxEJg9DQWrGlJWp'
    b'Omo/83hJxH6XkZgHC5Cpbk8apclOOA6tDk5gkUBTwmJRhuaR+IuzMNALEsyDAskiIgWkmkyyDvNMWsc8usrrLPppJTMkVsBse3Ht'
    b'UHCivs9A+ctT47gPy7maojDwjNp6pcMTmZCppOLwK4sJVjBni1/IJwKhrnInmD9iYcYPQdF2Bts7AaGXKLoQiDisRp6fin+N+9w1'
    b'CwzDPLG/uSK5rjE5va6gPQXaK+1zYVXEqPeLceAZzWjyj01mjz3q9URNoDT1XQ25DdpJzxzys+WL2pPjXXrEMs5KxO6BXXnx+WjI'
    b'pKQusutcrQeRM2Ucm27La1xv8qI33CADNJFOq/XfYQZO9OqYv5a9+v8//VjxT9Z9shyA5Cf/EhECLVybZ2ivai9bdeur/kufCm86'
    b'YGKMi83VqMJNt2Nu7w+dw7L1/TeydU8L0/l0dXPk1JqgP2xpXj0pJp8iHnvSNLz1p8YdCXBU5gY0FDiuyrKXaDSMMg2bE0g/rNCY'
    b'hpXxOEBnM1M0XVDEa2m3RJqDnFtudlZuKU7mNlJrOU8+4yb7AVcszpYBKNhhb5VpP0ZftJr9lhh0/sxuTUgrJhBWqf8rOhDH39vI'
    b'TLzdxLl1SMtRkSRp3zVHQilyossy5tuPva40a7t7i8z9fgSePVIFgZQha/PLiMgeaMUbURjZFWCkL/I2hnG8F0CQD2s220miHrS7'
    b'ZJ38/ZcO5JFdhXJGXZdyoxoJYRyt690SISAJlpqWHZx8PVj2YKzogWlCiMI86JBDoikgisRdILOpQ00vsGIc5T+jhVc8Zjd2n/YW'
    b'OpuDwZ2s19SKjdycNXlL0LM9OAYd4GbC0ip0UNwE31CFJbopSAAbR75cJhWO1/VkZH4v6JGaZSRbKXQifgbmhoaG8NwhNy7GRXd6'
    b'u5bjrNzsXWAmxfqKhQY3N2K+Q2DjI7N2n3zw0V3XC9rH8KnEvm1ATrfBVA5GJWacReq2osY4i6jAsGVAAQE6/8Wn1bdU7py10C/e'
    b'IjBQq5vs36p41rGgGQf73FNrEKFGCRf2wcRd4yPtRqKhOpBpyHRnR00diAV4C39wx+CFEYgPkVwYvlosGouJLMgwymgtakVWZOiD'
    b'iiL3aPRs0UhymemDG/bcLtYlNMfgRbviEMNTXDdYD193nABgIP+XRaGFkCBKUZ7qyROATAsFuBDRdCjUuYjo2WEXKXkiYX+iAvns'
    b'aodw/KLGZcVkO0fENtQTQUoaZvY1hOqHsf5TGCPCyvUMWH83/EmQn4yInM9xYrHT8as7rh9cllnjxbSlvHu+Da7gUCMxIYTUa4Ge'
    b'k2LZL2r54lWQNT570S+DoiNCtnm51EXgjrvOdFOB02g2z8n42DyacDtaEsovC2p6rHpH5Wpj6C4WJYk0H6aawwT8SOVtqT2wMtP0'
    b'p9qGeIKhIQ3YSb9WgA7YUUCWoEfj51gE+wvUDxob7XJ+7IhtOIC6Kkh+Z7jVbWGEZV+8Nv3tEukZUBqmeF3ni9KMlRMLZ7FcrXD0'
    b'9pzpBeLjmXRJfoWiUf9uhOPYNZl+yw4i2uJ7PTOVZbacL6fbSgwOYDWlR4t/BnswBTs5eJDJESYha/AqHiNtnx4jnYYyAXTdllSf'
    b'0m8bvi5d+awVoc31MvV3xEiKisX46ZFq8CFAi9mdx6jWyqbsR8LeihB89bBSQW7EF4fEXitUc9SwJ/emgl2wOu18Ih/Qas4ibH7w'
    b'5Ycp3S5v9Gsp/Kxv13M/D9j5d6q2O5+FOASxz8b5fTVe21q1UKPSSnU2Fp1rH4o8IvC6JVCRkL7KfgUSOvPrqJyAA/0m1LJF6NZz'
    b'BnvTVcNZ19K5T7ZKPgG7Fuvn5MOZ+e/CEGvrSCo4nXAZ+ehjj5kow+FX0FE0/Km6ZA3VhLfQ7c8MQLd+2J9wArpafDqCGrtxYtiO'
    b'dwNCj8SMRIst3AtTbQKeCJ1pJStJx7uCIr6uOVihm09C/clIt7O14ZHu8vDmKZiGSzAK2z4wiQnvat7bujgtva6U/1w4pRKYiF0V'
    b'AgbiwqMp1hEEQ2LIIb5g1JlmHSuE4QULlTPTj6IN6euK8MPoiZGqHUyRYN/yCgJ8YdtAu/GvbNQnvF2vzCDT3MaeqgQpIbOS3Mr3'
    b'cKn2FrSk5AKDXFa0eUK7hCR2UNI/i+gRGqDT85ysb1fGH/I8ZDMdUqmFdmQMy4r+KUvIaSWPGX6gRBXKqjJInAuajBtrC014lE+J'
    b'3VqQ2xCNwu+JVzlZxrm7njsHWs7eyKROYfjHBSDsn1glfo8bIa10zUkj6nzJRJA2neyqLVaD9zuZ+bdOpzklUsHV8LqxeiK6U8ef'
    b'sOaqIGDc7yi+r+p14tWjhe9gUpFi5vWTloYa9px+drYh8LBXyMoImmxbHPfgdc1MUptYUyfjDu0ycEpgtdZ2VHJlaMPxou+k0e1J'
    b'YnWNtzwQARpjMbG53gnfdJ+G/z/VfwTxcm966aTpGkABoU0egUo3aBpS8h3V3PpSDAgndJnxaTPp2ViZ5P3FPjAm3vTrCCedEQNs'
    b'CXACRtEzcC722ivIj+dg22Mn8lxhpxbkDuuHVGAdfK9WJNA6ZYOezKmDVBRfgbGxxe+DjEzLuT1GobCYPrwTP6FAvro4DvVO3tyh'
    b'Y8LjGVKzGgpJ31eUCsuxLvndoKxXbDBaFcbWCRY6+YIy+aHJrSDRxerXNx6+JbMe6F+VpzwKmtlpELb/rHKkie2cie96z7xgXWEL'
    b'pQV/mpF7/0/FoENFD3h5d7WFgrX/WbhxHf9nS2yzJkpA76VvwQ3Gns+0DTImimW7B3Fy1+XQhZ+XqpNx88iJ93K51X/UVlyOPWKZ'
    b'GHtU0AKw3xT4IiemILoGhwA7QMgloy439LWPCVH/E6HNHQhkfoAnlnrG85mhEtnm3dx0eHsrzKGcigrCQ0jThKGsnNp94fVBxCSm'
    b'57uG3tSIy0y1AJCjJS0P25/X74n9AQFO8tBkePJ/w7HmAntBMMW61eTuzMgXmcP9+vP3Y0z3r4X9H9jE8Y6PhUWDJzsLyZH9k45u'
    b'pH9eZ8WvjyQkUkcVHnTUvA4pLRbs8WLOmEYKmhldnXSa/MnXtVgPoSEket+NUmgTApjTLNX5eFlc5I3QCzCK1xpTSDUERJ+tAnyK'
    b'O6rGg/7Nw0hGdbh0FDvJBsE1Qm1RHMECAz3zVQBr/x8kTilSejw1xJNomd7YLFGPLnKlkvegvzNm62ivnWLgwMdB7XkMb6vE5K8K'
    b'3KC/+3lk18gKoRgWltSeomIskYTCT3smvz9TIzRX9a7YGEVqsaJrkmN1W+f384d7iVHj4cXnoNuwdMLCNv53ygnL1y46BauDGNmE'
    b'Iy7dKSZbg/Pw1DSvjC9YOsUVxvwBIrjYKBSmKGoWMbcnfSAIu8ec7vyCmnvjKy7RuaSYAH3hDiHUHIeQ3AvFK1kXrdEnSoYfiTpd'
    b'spT0hV7Y6kZva/WL/QlTZsnnBbD2X0t0BSj58k0+y1Gjg7dVIS3J1zaPeJUzK139CuO0nJaVSwnqDmamzRsozbMWSV5n4MhqxIIx'
    b'0lttN7agHwLl9GsKJnyav8AEBodmE3uLU2In/8O/wv6H/DXqNGFywpvXEIOM5ljq5iO5EPBW3eFNyo0v4/qsy3KHEQp8u91Rqa9U'
    b'kG0udo5R0zI/1I2uUwI/CzHWABKhId9mkJg7g/YURbKNNhY9ngV+K3acsD1I2WuVDkMfRuq+hOwe0b1xZl3tsmSyH3fJX/9q1ULg'
    b'bb0aE5gY+lVsalNZRWT2bE9ElJ5IneXQS12FSRtTS8OUi/wRY27HYu0lh0xYfk7x9mu24yOez+nqXvIkXG4dlA8L2Ghxzf7KgckW'
    b'puQnF97ihTsuxGt9ReUCce+J3QIk6SZikJ9SA03u7VHFrKvqX5hnBGV4oYnKauXKgNMDlQhVVhHyYOfdQmMbjwFoMVJoFPRNvtiA'
    b'C1YAHjmlVvHJPnj6UQSiYS/zJa7gOdha7f4kz+ISWuMgSXb62GdpmVXkLwrLNSQ03XIafkdFNuFSblCBlOgbb6daiCBPRy+aNKkI'
    b'9P6nV60vNsrRV9+VPVyS1nKs17eqH4ceIcdd/+QB9/ROizHXVJ3a3Cq3uSF0rblKb1ORnKWBSrNRZDf1D+mbPCBlgdTH7f4tFDZU'
    b'L5cPLDta6yhGrjFVFS0KoVJT/nqsHZJT9l7bgWoP4zfp71WqoqvBD6c7XcSGv15xZPZbnhH5UTV5OsP4XiX2DmtGOREcLD0DHJOZ'
    b'DHtIjM+MHmELMdNy3rIj/S1hXZ9v11og63qwnt3lEgvEUcLFhxli4aXS+Ll24A6O6aKBYcWSEKWsGVjPINTBf9HOUe691OiFe2dl'
    b'b05aElC+eCCiHnGBAoKJgb62dbSJbyCwCk5bJCzmV0LxFAGNnJFCupVsgXThvy3iH4A3B4NliC1V9a1Xc3o5J4fH2/sQs7ohUIrF'
    b'/ISRTRyEP7iHPLHytBuEKSL3m7z1lgvLssWgLtf9VJbkux1iIjL0zTLatbKrwmBv3turxOT04HKk18bRN3ibo2EH/teXzVDmIK0/'
    b'uZaUwDSZmweSvjc8F6w5SkfFbPzrfXa3wkMd6bzpVmFmxWMLPNsz51bGVzbiGuJFaz+lMHahf20ye3VUxyGsk05KpnJfthhcEczf'
    b'roujy0FU+UiAiqtNdzLiNjZWqW4LY70y2OW1cxhPOv87aQIFn59eX9OHjrfXx2m+deYunMlfQDKB8rt3EMMqxrcJI/F4Qq+ctQNC'
    b'2bEdAOI5sIJLiHj0tXyl2UFXeNDhXynF0gKORsSNpARrn+k16mOmQHgNclQo3piFmw+ZOJU2KyhJcgsPYSuI5JJeQaeghxjAR+nB'
    b'gv8iFtw3Vr2iwNweZievM9VTqHoZ7UvbcPP+Rxx9eV30fLl/qOOOLpnK6Br05LuedE+UGEJhmv87RPtc8vYwua3r//Ez8Ik60x6w'
    b'Cm/ZpBgl0M4Fi6ahJ7402hCSDJqhjKpL+bCWfQbBDhj60c8trPz54OG1bRpmeHFX4XBy1EgDT1hvmJEp+RJ7fAtMAUO9oHoeTqSU'
    b'oCp3o+P8DSv1l4k7Pi/VznqD/D2JHOwtddgakUPqVwyBMlpj+OtBQVxUlkE5lGioqbMMPHmvwlG+xO5i8PiXy4ZiVAaicE6gQ/0a'
    b'VBhmQ2tRS6vJKh+hEsx7NfAC74h7BhzjrA9I6FPiMtXjJBXZquxMYyUMiB8D9kYK9pAyN13XQmETFseVqhCXk/a10AZPFiQlK/bH'
    b'YBQzPqOSdfEq3fbo97WNOasRgRePp9vhHmZROqIHKMt5vNup+sFpPG/6hExzk077vJsxBL5/4Pne5SGoXPVRO76tD1J/FJPJHcuQ'
    b'n44U/vG99zfw3xGliavBfMO32LnBSBMnnile5b+ILo/bIcQsQDeoycJeczO6hVSdFjrzzWi7I4w9Xr7gDtBKhx5fpaTWEFgKjW8O'
    b'FtUKGZSKE0G+bGzgYh7+l9pyyoKMeXNxXstpFKGNc73wVBnRcqgfSseZdEcRfbY0d7JdZ0qRQ18xE+8crYAuC6VB9m7wh1KeKSSM'
    b'eu9YWlPDj/9oarhtVO3Ub9bbsSCX/OwBY6YoVj7QOkLIir3Ot1LWMZnz0kBpzduJOfWsLznY3LxFzh92Owxrgq5/3Dh6yvwDMBHn'
    b'YAEZ8MeksSTKIqT6fM050JNAhmMVWQzbKXNw9+1Ex5MhoDqXQk0XpikipXDfvkEhLyGSqeaqLJaEW9N0LeiZcdiJ6Fap1j7oa7+q'
    b'9X3ippxDL5qzHR9ZIqtCFn/R/dytd5SZpTGwCuXc3pVYe2rsn6MK/ndc6mN68rN3XkJwyzFZMKGsZr30Qmycs4oRLTBvwdRFlO2q'
    b'hzHhJbbFOShufR7CpxgXSo7KXEFhk6mz6+f5ntE3fYX+hv8kOND6kjnABK36aEGirqyfWd6vpkXMH+hPoQCatLgCWk9Ns+AQZWhs'
    b'Nfv3JxDp2BkAsMJQl+2MX5/2VuQ2umRwnw+nYd04RhDCan7wemoKsjfuQ0TgXoZaq3CnxeLf7nZqFDLcDO8r+V7y0Mh3i9kMeIbW'
    b'fIJ9lZXY9TJAjt+9aAxCTxm6qQjzNnQ4hwZRXZuA1YkHK4J6Gc9mc2Dt9fErg6VNv4TB7WBZXMe/4QOMvYO2C1iCdgIpUhf179nc'
    b'6YLpTF7LJw9BS2zG55JzNmdPlOsHhBm/BEU0my4gcDuSQd4KJJGkyw5IPldTq/d/vgx//RZU+f0FTVcBlUbVILD0rQ8f3P6ZGw96'
    b'3omMCln2mMw4Ut2fESb+SLWX09JtiXbjZI8Khet8xSl3BqCVMRPfJQ6Y+stJn2O75QA1631Zspj+NTXJdufMfs29puCfDUjMAY14'
    b'Da6A+iuKgGncwUp7wboPkY37MfJekXFmRiVEzF2ceQo+WUMME4458ZlGnUbIrxuvkE4kN0wjlH5oPNjmVvork+vQpqBtCpDvO6fq'
    b'Mie3TyxdICl/KFbWOx9uaVbnlqaQDlZCxpvFq3tEM/RKO+QQrwmRX61pXQ+GaTO4/OU1hw6jQfpSbvRzfC4sg/lxAiMddc9TWvYT'
    b'fZJ7RSlHYRLq0aIm0wpXOcgJf0/JkxkuQE/Fd2SEKq97hiHUk46V5xreHvgxVQUoAUfdRK5aNpYGVwgWnatfPEXirqVx+mlni0T1'
    b'dRd0OUCcXLBVBdt17l7/kgEiojydM3y7eUhp1DADB8dApYM8GG6qoKdAG1++erUja0oivCOttA8kf4oIYj7E4K0GtKRezP8J2aRK'
    b'x197ydLFodijoO/5agegwvWbi2RLfv86ZErSspQZEIcn5ETQIaCARvKa0QYneqFrfgu1CipZEZ7FZ9Pl60d+jgKGHMDK5a7DJ+Az'
    b'JILmoacpB3gI0RFwCnTa1bbcuZUywg+Alv4x6z257votBrBYpsgC+9m+ony42hCMafC9k+FIcQXWCqPstWTYgYed6XrFr0uZfPvT'
    b'CpiX1jAEDSdK9e1QHCY3tOO2qNYDeYVWVo4EXI3wkTW6KAxNomDdmh2NHlyRKTSwZ9LBkV9xo+Ifb+m6lPK1F99EB2XDE/XcKgjR'
    b'FtOETUib7Gc5w1YSQM9hBjsQfOq5JS2N/w9daeKjhnG7s3C0cQ1BRlApxfPnDoFNUGUJaoC+1ftLgnrEocAt5fQqhYN0duj3fdTI'
    b'S8nGcinRhKpJncbYIgiUTiWoX94KcOgDY+vxaD1mUylXXyQOGUsvpVgoIXciV9eNj7M6QcgQrTfzLiQ5N57DHo53+ZWGNw9Ku9qe'
    b'POjVeGmF0MUuhmG7NyXt/xnNi/kLsCLHV/BXHHLCl2jD2JYkQ1W4VCXS1E6FuKxyqX/YBjOhw0w0dpot7uqOEt60kw2Lm1bSGNRq'
    b'u0gOEgFm/a4DmeYjc9b5ujrHNkZbQyatz7oQg6zaPTV6fCfmUB9CuNaaJUyqtcDJ2IFx2/pWC/NnHT1v1neMeussY4OPKatRb8bs'
    b'aIsENkKGtOmpR6xT7qcZEnCnhMYupYuw6ZSRX6EFtQUFUmv/2sdsQONcKQdENDtxATyBFpKp+/x/AlSYiJdx4QJBTL/8YDGRJ0e3'
    b'um6g5v75N8B9EmmXAPbXgsjA2JEayRTDlwbLuYGV/nufZpGBklS6lQboKam3SY/lFUNSDu9fnUUU3n9L0JFJPG48uMYXIRMA+iQp'
    b'yhhCAp04LJEiB0UZi6TDPX4bmpn/E+khKo1XD3aRkdtuITht6VpztTJPPQwnsulzndOEhj+rnIKuN27/Hcsl3ffmBwoVL+rFkPEm'
    b'QEumWn3d6Yww5Q7FisS2+uL+yM3uoIqsm/YCEDt+qr7lAYN2f2UbbS1h9pWZ49IFZ4fI9fFtcGU97SaTuKegLWs8flIi+0P9RStr'
    b'+XWTBI2GP9jI97zp7t6nNfjRBFBRWD3XFAU+h7BrNuVIbuxyH3ErO16pqYNxua2LsGPRRjSGr0xzOQKdiY+EjtBZ6OBpg0JDyoLD'
    b'JuCwUS7whnFHZIG/sNhflA06T79v+4ySZO9rt/oZZG7WTddC4BHy5BSnSCsXdIs8x3yQLNsW3l27P5T5ftEa+h8vGVyyeCyI9Tzp'
    b'3UYK9xHlqrz0VhLUKYzMQkVIbXdO/pOvvAy1JGin4B+N0ySANaKthVdEeWAqHjZ8imJWPS18QTD5BCpXvyN7wDYVRcGjpzpcdh9O'
    b'5DSc7HsIDw3QQDCy2vNCmZi4GbGlx6U1yD/FuqhDeStG9v4M7BIShZ7d3pcdS7j5EDeomTjlsNnVEsMP/nkBX3bXe17aHN3h+Evt'
    b'evbG6WEQtkh4t4i+BHfikwSezvPxChpLu5hnWEDeWqHD6kp9GfM25KnngKTc9i42eq6PnrEAG4m+8QKBPWeDX/OKItdpKPA7cWd9'
    b'HzuZlJX18NG1EteL5cvtxXeMKkeRpDSNf4ACpV8X4zpiwPwju/hVNkexMnk3HpBvh/ivcxljbARuEcSEKfM4LzdnwSEkapQRw1j0'
    b'spGPDHuFYouEFLnL7GPC9+s87gzewaA8mSvnI5F460g66GVpg7nzs/Vd/sxqNqK3THSnFdkrThkyQmrGcUhK3OJFxJp8Ni5SsdSh'
    b'e1kHu0gQHlmyHJhqRyoIH0YH/Pf9GxPx3bqMjt3E+LDqYJjEaPqfPrnCQw+pld+HsjTEghw7MaYq+n26qwkcDevXmEdAbuECV+ke'
    b'DOt1v4CKDp0rcS3tyZ0hJI3+GH2J6yX+3JTON9LNKmAA+1oPhSGLvQAq0S5mEfMmhkrTquFGsG9VUJmCD/tz6Mtwhdk3L5r99Yge'
    b'UsvaRlLexCyltjOAMa9c2oXyFv7t1/zMdAsjQWPtZeON28UfKIyjkVO+a5olzQP7UmQH7QI+b6TIV5LBc1V+6yNmfmklhPvhzueX'
    b'Mz5CncFq8yd7aqauKgcLzoEr0iSbTdYlBJ+6xySvPb8eLs5uCPCOppSXKBxWeOl8hWKcpzmqy1NkQms6RN04VIg6YuZ8HwIkObfU'
    b'vrNBzaEdRiRS9DVqDSskgkdcDAhg1954DER1Hi+f9VAVqd315cWD+tJu/N7LuAl4R4MeZPlVEd5reW/1bgB7p5ZdXdIL1h+Ew5vj'
    b'nUlrm5RvjEGBxCfNfVzpMtSriPnLPW6GDJY071Gky/7RsT1tLYYtX4bpHuqOeTP/VBX6E9HpZ6owCcS46gP36C8fig0bVaXG5cGp'
    b'S6dti4Sm/MOzVSTDr0f3CaRfxbM1+twzNPLEwAM9wyIoDMoVlVTiHVbnKP+HhtMsEhKWtOzslKR31xga0D/6ZoQUG0+JJ8nmbDol'
    b'Mwjh1O/6D3AImHqNPDHm7EIOmRZaSmqlugMKhaYFz597+Ds+A/JwaIdnNFwmJMfp/uOOfO6zwHW47PiTRw906bKRhboT3j9tRv8D'
    b'wb5pKJ01rcfdoegiDblz3/92t2SnFfFOt9jLgHV0koBfH4cqMKRnQW84UpyGKw3GLU1gK7RABX8wE5qH5SQt1tcoVMEwSxGjO84R'
    b'IYR6YHn9WpPhMc/sQlGFuFj//ImPCxkATMaGn6ba+q2dHwDlhHXis9o9QOzkK1yBx1AfRkuGVm1d62G70ZMZwuaL1Hd9+CLDbG/8'
    b'URk/13iwPyJXsHwnXyv/v49PkafJg07m0ggzVGxX1k4pgaIhtA7OCLM/kRWuZzEz7xU4v0CQmbSqJecaXCnHAFdOWxvxZNQXFxO+'
    b'CTZp8RDZaRmescKT9hVeU4uVKepjlXv1+Ez/JsoO0Qzh5wHcFn3sHMfyiEv/Rx0ed78xXwD2TiVeppAGtlZzVQxg4nVe7+PNCJAt'
    b'2rQYNckkbjaY76yBToUk7W976UlHYLvL7nER8j5Q8Sx55mMw8Jhe2j5WSh6OtyMQBFSPrCuquzMySL9Do+PvQsGD8tVaEwUcV1Ij'
    b'mUhXZJrK1251M9PDmAN9LcW0EfuTspnsKCMxy+Umr1DYLnq1L4F0PkrURtgEcibwYVNPboI/XDzkU1UAuODyTbZZUA9WU/MNZloS'
    b'MMwctuoNZoonakQZwNzu0ZTvoPpoEIgC++1lnX8POKv2wfF2+zjpcsPGhMWzN0jGdzw8QJ94q13YePcVffyO7+HwTsJNZAuVoM7P'
    b'gbMQHhC/odWuOKFRvMUZeNvGMaA83ZKnBD0n4QgA0bhhDRZamQDhB2f3iD2CJ4NejJxvdQpl+nOapYTZeESBW55dvrwX2ETXVfU1'
    b'gU6dR4ytviElMFrVbp2vBgEtt1OQJbPRQlpowx+RUp0PdMK8A9W/4lRCfVO/dLIgU9V6ANQ+TIlpzEy9wpde1/uykf69gr+MzxoL'
    b'LXXlbrzvNffdb/q43367SNLV/eAciJPxqd9rUA24gKyYAAFaeVKiJ5WjHv1AHkMTchYp5tNU5L9VXA64/x5bRM7hLkjDJE4FNmok'
    b'ZUUO8Wtq99liQSKrDn6Bd+fFG3/w2XsmGs73wYaf5zQNfYGeGjEQ7vjtIhs0OuoIsWmMZri55iiNYhGLo9GJjNF2VBNNcjP3x+Md'
    b'/OW+YcEhoHUrwE92/FbOylzPsqW2ZFVlPdBdB227D8aczXzu8qGBe5iatyWYPgswB41//ffWV0jtKcxs5DHRyA7MVWybTwrfcieW'
    b'h6Xh60naOciYhg972sMOdTz3/YPHLWu8D2oODWbpdWafksB4k+hvBGAMaa3Vgfbz9Ybnul5xRbzrh4ShsZhTqoBPzlaYB13azAZ2'
    b'+GzoHfdEgVtck9AOC3YZXkJasJ1ri/HtWdGKYqfqwszd1nzhfvgZTNrXJAenncRFWkTn5yT81HfZi8zR7D08wXBTL2aXbkHck7uE'
    b'cAc3NR8vEqzUb1YrvyK+RXqmGZFwQPPTOFbw2v1VfeGy5MO3yuUAs8sai+NpPxUVEQN4LeFXcxNnm4snyJUcs0QSOJyxX+GN5Mrg'
    b'6OsrYVOLwK8FmS2qv/W0Og1ARqTwmPd4g9dpliu978z/uXDol9HoqZQLiPQW+O3GZkeD7Dbcia/+1Vwpq6ZsbQBmU810IDIQiBh4'
    b'EtuUJQbU+T9xbHCKBpluewYKhi5DPQm6P0VtDDLK2qk6GE8tIljDxcXHZrhhwRKfHmtrWsQrrhggYwt1CuvUvHMbi0cx3lBbBoD7'
    b'vTPfgJWfshidCprEfBAv8UHp05/0Izp+TKjmc4gi2990mO2Dzlw86mhJeXOVfIyhzgQ2KFyBtWC6WzN2H/xwCPD1u1QmY7ceC3kI'
    b'FPR4Wxz5fjtaN8Iig8Uq5tkOv3tYbOqs+NboqNn3C/z94fTaTucck9tTCuVCSXAgcbKq+TUORFUaInUxogsISRrzO3Gb8gLWM5ee'
    b'WocxT3lpNfpJqen9iA9Q6nf5zvsTlemVNVqQjLdEP3ELK83eoxXv/XAln9tjhjsCzuc5C/yaCpvLYhl44SJ2bKNFOxjVmVcZSfQY'
    b'aFjSZ1am3Jfn76bTEVfLsFZsq6Bf8rpDcmEUU23MuWP1DHI9By7lHEYQdDYxb1uqsnrlhEBI/kaRIWdJGR6hu4jOR3qA5tcK9p4k'
    b'+GnGAchIV/4zaNlExO/cAeRctHKkdZZfGTlKQ1CmpK35PreE/2RBXhVJjudfE7dbWM1uCaagOZDYW1UuApM0A1lrtUefoAJcvK7i'
    b'WLiQutz1FyZWLd81h4iQEzV3Y2YmXO2spokJeM17mME+hx9LOvpDOY5HHuGWDGnNvurCAkwlmSZc780YXzogb1UkoV9PK/M43uGZ'
    b'ql6h6xXDs0yvHbwFL/0j/nmUywTFUdVnsuy+lnTMdc+zkOmpAajbRZqDGMsXDUPcu2BOlbnY/aFwCL2NdCIie+HX5R6nqI53zVlU'
    b'A3tZVOIhTdBpyZu/jO1J3zM4xOzd6ZYCCGrSCp1JGUISKcQAlr6SVAgrVKRwtUM0C0mzaRDxDmMM6b9T0oJ2FE2PTFpKaKApvdyF'
    b'/uIdpGiCIhun9V8uIuK1J5hWI07L+ym+kcj609CX+XHV1MReFAce++ylgzW2LYSgGPMQOHp+W+DB7TEaDvZpgosKAQUMPPNLRG5g'
    b'EWvT1LNWZiV5VMhmxhYUP62Q0PW1lliF0HR9ZPVkIKbNHo46j9H+Ee4rKyCVN+bLTjO+5BrHtCOSJ5tCjFldHdUYMjD0xKZfwbzf'
    b'ZS1WXLcCThNm4ZjZJCYMh/gMJIVif9nqrlCB+zGtML1Lc18YrMVbtyWnfbgnvDafvrPDbSgWKHenQ12gpyj1g+GG0XwzkIu8LWtM'
    b'63aqRI/EHaStYIl7ZHSOyI/sXuMS8MvX9ViBlcTtn9sAy2CJat3xOkijjxo8LjLGQ26xZCN3xH9m7stpoM10xp0qvMnjRVUsEONt'
    b'VXBiennVK0HSnrIpP2h3exMpJpHr14y9qj33mQYzJN/UO6kBHENp+mYIGmR3ruZWhnByUVWrKdPx+8yQ1XblzyuHzWV/mBDaJQwv'
    b'oaaeUq6caPA4KKV3wXqfqK3nQUj8QyUD7ZNZDjVXUZdgpfXv2A3pTAF+9uINEUHau2SxY72M04Eprd/6rjJtY9alUjKVs2QnyYsP'
    b'K3eSYQQosCEiO3GGXyDlfJDm4N7KL9y8q+Ie0scGVSQ/WB19+rGuaIrmydUSBcMqV3iPZ286AP9A7F5JuBaLxOUS09aNWODOC/+L'
    b'Wowp+p62zAQeT81Mb6PkZMFX20gl9CWJEFLyuM6a/AkXKGrUV4qMRX4EW6D71po3SrRPBnShRGtzP75fL9DdWXvX40FR6xNBJG6e'
    b'gJMSfn4RtnC/sJP81Bt3M7AX9EShE+cp+HgB4rvyu2FOvLrVxEsZc7eZSUmZLZJUi121qE/Qez6mbT3RDwFTSTxNc9mfixsMFZpq'
    b'j3Z43Z4hCcT3MKLKnY1W3qBSvLP1tIxljGFtcG4JARtQXAc461DtAFdk7dhG6f4sFuic9FLU1yevIlg+NWiQDTEhOy9RQiVzgkdP'
    b'rX98WxAsZPbuN8sKbPZ4GAa/YigzjgaeCDcUVjrIRVUVYG3OB6GbjEG2I4/6owXlZYv76FlgHXa2v0GI9cWa1utGdHjnTrgb85UZ'
    b'reEllFgGrQwskPOly89Pl642PSr7Q6L0RP9kDIBm+kPSsWXSiiKq3yxMMPPXUj/YiGouTMWU7dlJGAJsaT3usq9ez1kNc5KwLAL1'
    b'3SUL9waWMaDyLqkS3MFWEUfy24VgjoArIYKMxOJjNdT7EAn8sw9z6ZgV4oFB66m6JiG9SdjKBVVG+mmO/RS7PGbHEuigBITmyXI9'
    b'31zbsc/IsbTiSLaDRec8HwoL8izZVSzeHtPbOFi8X/f/tGADWOb4OIp58Osw74PHmQzxztz7XYJN5YvhoMqY9S2jCKzOngOEEbve'
    b'Ik1ud/OkJY2ld6m1VcbBtxquk3LuhUuAhCPJLkkLvSp4lDZx4vKOse0iD5dwG/aYpunDC1sqORVVw5Cb4EK/BEP4j7xLGXpRm5op'
    b'Yj+3ubekDoiKJZ2NUy34HBIybAbrRYhdbsgvPnkwEE7ZP7qe8Xc93GO8QbMKmDKD4W2khJvVXV43MQRY7R2qNJ955t7EcWa2FZZZ'
    b'bMyrPBboActsWS/tLIEG0OmAOZbodMkY2jMPqG5H71a9IDCF7Bh074CEre+BC0BQ9wH8z0eKC46nN1oRTtZQbv0I1Qzd8ZLwu7cD'
    b'9+daJ0VqWh8PibkdudDqfOCVB4XaMoDt93QXMfLj27CJodIBjSNy9wKIChtUJfrihB6FUgxfux7xwtKmPTK10i42cGB0Fk7D6M0w'
    b'3WaqFTOUz30fgJspxsN/wn+cgxGazm4WTThIm8Q4RER+qew4cufdDbUErwm8EEQi8jw5tD1X5xzzzQI+4Y7ENttfmOY8bkO6A/wZ'
    b'JYSWQ0MdQF04kZ1PrmIb2mModINFUz48UOKwf8+NFi9JL97LiuVoRUWQ190KdMZtzBnMPcSuVS1xFBCFNVUNrcu5kJanKHu1Vj4G'
    b'Ds6menAhBHPGBDDnRRr+OEydscudhzfGsm/a6MDqzer/kdLpww2Ff5llTJR8N+otoq9kyyyBGVfeXg9P3YFwdF+NVUuwSQIXPVzU'
    b'vlHSNHApqgF6XQc4NHA3igTKfRAb+AX4v0FGD3N4dtm46Y9eZtQ/mpnkwxEw+0+wDH/FsWFXKW5OBY99hPXaJprzh8bJxPbEdKGM'
    b'frKsusINDwt7Vl2aMXPLSlglDpoMfGEAgaOsr9vG/0qrZhGTnEXeid4BvQRVJGI6P8pmDp21ypDbQebQUlzllBDV5GvejrVLzCov'
    b'POTRcwTyHqeg7w9VVlhfjv2uCvhJ/BNLCmUw4ixsYbENZ6hPBC8JMulQeD8q8938wuhrmwiIBwmPOjd8/FlYIzO+JScxGFLZf+2N'
    b'DUccEQJVutPBjER0rKKqNovTTZIelVy/uz6L1Y9ZiKIQCSAowp5lmk3LbZ3YanpakFNSZTRS+PdELNYejLsluqWAFoxFRzqbrzeW'
    b'Gzzt019zgwa3lJRBFTydzGk7yohUAj6zPwFMerwwnX9jBiLrLgRhXV2H71+Q9jscjctBxFZxaaCJ6KBxPgbwm9EO2bxKQz7jOUlv'
    b'yQcJJBn2mesPmld5DIs2BL+Sq/ia8M8BUxLGrwr3RTK1KMSl8PjyuISjhGDGRlTb5/jdl9TpVjTBxXgZxRTbQLiNoBTmEq5QhZkM'
    b'yyhFkgdJ9gwAIJ2ups1u5AAyaMuD64F0DsgVhYsacQwAALq1yZzb/Cc6Y/hc8dzd4G6N/iD1mkKoixdpTTwsRMyRpd9xev0M2qX5'
    b'cohQRyo5RxWBLMJzoQb34sysysVmd6ZOY6oWnGj6dClzAys6tNg+L+t0bCP0WmKrk1PuRrY9Y73+0Kj06GNGvvr1tWUSTUP04jck'
    b'z6Zs5bkP/Bgg5DKW7P0i761ZT/DkXm/XCYRXtlQThZei+xAJ/+pFxs6Mbnf2rMrGMPLzOpbXoC1NPqqnbGQ6DwW3nHVaUDQmCjjA'
    b'70s3rzz6po1RQySkad8/GklScvkutTB8KR4l/KnhgB4QH8lB5GFolEpHF9SJnHvdR1kHpOL8pY+VXPSKAm1OGgttmfstY+ibhdCL'
    b'8S6V74e1KJ7FQmbJMr3P5b7vu9D5tfH111AINZqZi5iyLETBy39effhc40DT+BDqdh9vyPfA+F/arCSb9x+B5aJqzI9FuQsab71c'
    b'fYXOcaFvHYecIs1QAc9WGIe0Xk6Nu2Y7w0WbDvlQmGdw81+4l3ebTuFha4bnN+FpfBkipFVb9fjsuWaqQj0pNSLcM/LdIpHgnaTu'
    b'ZpGRFfFFLlrrZO1HJw1ZzCseIHMUn24odGQCiA54XH7tQnJ7HrnE1OBa94zzF6SWdZJFd3OQIeZq/x7Vmr5zt3TqAnEqHOA9c7Xw'
    b'zAg7TnpR/ipa7281rdVVAXRUgI3w7UvjeHi+x4bSvFG6w1Ao+vvaqXR/QD86LmNayufgofqLzMRfVA9OMj6+Q3gXms7zbWkmHyDB'
    b'UtjiZz8rixNRKVGvr7ZwTrqr+rJSE7pGfideISCUpJG4oKEf0kixUIVFtLEbOFonmruInMEpTnCVtNo4rUi/rk9ftMcwLDbp7SPz'
    b'u5QTw9KsGRhsSAMoFFdXYPACkZh0uFa/KFjDmRm9A6qVJQirMT29K7oo9jr6mpyyVzCu3jVsoK3dHffK90yZSt4zebYW3snHux54'
    b'iugriVglGbj5lyZ2akSDj0+BEg8Y7MuBLclPY0aRvoApUmsnhJdcQRIJ+kSNVdMyPEc73NyPs7+8AIbGWiOii5sIa3JhatBC/PRd'
    b'jhbIbr2MQ+GQPcrE1LEASHSevNMHnIiqo6Ka1NgNUvxUJhdQpbER3j3JYp+Vu4/+vEVQG3YUHmMBJ8pS50frephbgsSY2+qfbsAx'
    b'9PfN8lXKrE4NHh2lBO7pwPeXXNkEfP7yXSDmesb2riRu+R/qbTZ/9jeP+SRpWXX3k702kG3/pjaGJ6WlPaZHrhHvKjaJpRJU3iAc'
    b'EpzSABBGWVZ7zyqvtl3DE20B7lMUFMqLkjYyoPzXloofToqAgHC/o4JLQha+gByum70PVM5vMiTPUEItcEG3KgGzE0kCCbV4I0tW'
    b'2hPh1fXrrlTIinkaSBF7QSAt0ye/mfatZWBgbPMrYhe1hTaY9xSO/f9zG01w9bKxEJbvVlDxWR8WAjxp3XwDab1mahOn3b+T/Kbx'
    b'DCGApVv0iMVK3xZ04n5pWgGMFrrMXzGm7eWjRa0QR2PPAUTTA3InqBoXsBBERy+ak8md3exRvSKIbzceCOakQoIFyLM3FssqNGz1'
    b'XTGk4ztj9ZLNPOjzBd6e8blSc+poEqd3z/BSi32ve5+PmAeVubeKFi+KbhLEImwpDfAnyoyXXBQuoVzKjAg0xGGSec6W63SuvCyJ'
    b'YoR+HDesE0vSHMfxOMZlxu9ZghZ0DXjyDjDQzZp0u/gMihXjb4kFAy+1CDf97upxboFBdqbWmLXHekH7PWR69zdGq4I8OIDec1gw'
    b'nZzE2nj+A1x+kpSFzky0xTwj1lWeAbetdao1h7jSZBh2ZcHzkJiHIk2hATjjq5brSDO32QMRruDe0mAh7vBW16Wtsk0PKkcFSMr3'
    b'wXpizCyth4O4DWZxgjflnIBAmnrFGg6r1LZku+7vYrG9HWHG7ddvWhHFoRTD7o0xNygceUPh8DDYZx265UTKEF8aa0Zw69Vby8zj'
    b'Q8Dg8bHgCz+meMffh7v4y+onagIqXl9tBwXJlrjpEK3gPyofOvGQoUTRRNbIYp3vk4ae+ZDza8Iiuey/bZnMJ6GtEKi/oslCqN9F'
    b'YEatnp/VsR6qzUM3DBL8z31iMbH/EDWydL/e569ADjUZlBjDO4poWDisardDwswrUKNxzPElUc37ahlj8WD5WjjPz2cu3eW1CmIW'
    b'RP9PbNZa7fcb9Q6WnseT0XUEtxrVIWaXV5P4HoYG0cYle9274oy5MdJFvL3Mp+gWmE0M/5pnZQz9lbvVEi+lTSp0Hq8In2AR6W4Q'
    b'79SWWYvv9PcCKoXyi1XdFV6j4Gw3vzc4Nwc+5bZrqJwxff6VKPefyh0J/MiPf9ZFIk73V1JTmJ4LJ9R3i35isMIPkFFkxhO2F6WU'
    b'dJF02YxVccwS5K/fF7DHxJRQCBOfJGVH9uT9/ZedBmyPn8MKqXoPoSAd+HXPUvpEeYs5jDusIa/6VN4JAlGRe3iHS/raEfbqUKi0'
    b'kfNB4r7ZcHKtyrzYZLd3B3/aDuN2PmrMhLkabPaTabRqQCqy60RkyQ089j8VutoKVgY6cI/KGvn0EADBJwMBNgM2d7+KI2Pp0G2w'
    b'DrZj2TlxzNjp9v1rWNG6VHgHEAxoj5W6gURH0rrAooQwDkNQrlwN6bsiRmw/xbC+zcVDcye8LxeEJxKLogxdircMqMpKWYH9xBZj'
    b'l0R/NjYxuRmBItvE99oAH0PPOwcdno30Hsu0K6zjZa+V70ZNUq6zXEZ7pKvu/JrplUaJUhKNiy6CB4gNcu6EiZd1MK92L5L1Xrg5'
    b'JFs3sW/iSLxQb473gxIlOhaYbKljowqChjPs1/D7CtKGOOK0gAnTeHeMRKDSqMsKbnNxfZIfT4zQ2MsSrcvGxyqz7ne01JE3cg74'
    b'N9Yy61sJy5ybpFKpldSN+B7Rdq0YsY9nuez4zqNWNkG3ScqP18lo9feAXrPmYIRyDeSqOeyzOvcno9dbrZW0pU2aM5MlBgVBP71K'
    b'JO5bAyPpM1fbNQemQZd2+XZ5jJRTpxxVp1EZSl4pkPyQ0FGt2Bds6RmDodqgy01p2FsaTFCb1M0bf7LKRfte9HstchrXifDq8Tou'
    b'cR5dYnPOcAy4P4YQ/42bk7WwJTudtkcTnc4ncGtqoZ4rnGnGF5QycssLa33Dfph/eK2c9s6lOHOuVkdjeOiUF07kAZPWtUClBAIU'
    b'0TTsWc+0fkvHtA/9r5aPQ98KDjznpOkrpqFQconOuZLoiJntTA/mUIRSvkenVaQf4Q76jOYNDPm+IIFRQ/Kw+dcOXsQPN4Jw/kab'
    b'W3MZCN5buIb+GYuY8dXXwk8WEhRnKPXta2ffHp3/1C9/hyvFhHxBDuYR2XxnWCxLV2cUkUjNN1cX3u8jq9+qwe77M+hjDEM7JKEx'
    b'AASyI7fHsp34zPV4T6wQLXGCQ2u6VV7fMaOHk5kWJWt4AM0X2BNZoOiE2jKl2baeS8cBPaVambiuO1LOQTxNta9aZK0pRDPQHZJU'
    b'vlE/YKRGGLrNJ/iYVccIe680+zEz+EWRZfencu9UR/AfwJqulxmlQH9EaUjgDjNF8qXzg+bgU4bBmPTKnyXNJjRsAVlsQRNN6xek'
    b'Bbk6iMzvJFfLc45yDZv4lIhiF02lNfQJgEEijm+T0cXisTYLtgBTD+zUBYA8xxONQDBEog60njGPV1xZYOBuD40gl6Bun1HSxRvH'
    b'aIj2pW/aZvVZUlOkzwE9V7ZZsfOnjMIImBYye0Q76rk3AwZlElOHNYQ22BEAgSX+y172eeYFWM4s4wI5HSXbd1hkLrfBDUHKd9u5'
    b'1tVO75aYTDVwBDrRGoCj9SIZbIEJaXAf3f30Tm3Jlml+7grzxQpggcFFtxfzkVwflf6hm0wShdcGX8QwFSGpEiM8oHkxXABAnljd'
    b'xouvk7fjS0S8tbt57Yd51P7+5VdVZXMaKHrXBu1IDpQovGJabXbotMgHFjQ1wXGUdn/LHpLQX1GAAQ1isjFpiYXvNfgGxafyTbMo'
    b'uCNHEpzaNlytfZoDs+4cxTbJ1CNgfGwGTjK6s2EnhpbFEIzlIMKUxqqtwZCihoWfWRkBWN7Ur6dAsnso8h7fsxVFISO52l7tNaAV'
    b'8n7+ySEk9qBorng9uIA0idmkf49e9V1DsQd44QwxHncesMMiVTj9zBxBXiPeSb3fsr7syOmfkF8jo7MtRRIP2Kz558ObNRLjkn+S'
    b'T/Skqw0Ij8Zu9nNivzmoZeAPZA9KE9O8qWvDdT4SVPmM0Ih1mOBVVI//kNOji5U0F/wRHTi99JxxoFISPvqQzoOeqTWvpi4LKMFw'
    b'ji3+Cm9bR4pjG6fnOnbkyzor6WYbRKh+i3ik7IOYZ4tHYoN+UsEA7orbvEXHIVKlOfu7lmtbqN3AJYWaQrTM/0ErEnbAEzS0nVjq'
    b'yGA9WlJJRTTWUNSm6WPj4CP/bwyiJ74dinC/ZdPq+DzjWlLoBBRoKc5rrGRA+gNjMkU+YpvceR0tXjuhRyBXNfhBEFwL1CwpdpRp'
    b'EeSKJCsSWps8FHMU8RD/9RedH4oK07aBpXZbtVFR+8pPmKym2yifMms/ryV6Gi2WkjvDBazqoZ0xa7B29D65IVJB8GBaRrn3Uyf/'
    b'dagxzNH/g1xCx6To2r3fzyULgmMelgwaRq3ia/popkbIQVYQbz4R/z8+jKMkx5J3wignYraR+zyDfBcAWQY9PH+b18ylt+8ZS5zC'
    b'7CKNa2a+Ot5cgozK3jICb74r2ZaUlUel+kpYF5xWOqRF1t5g9S2JGPZhtSQEkshEHTimZXCf4V7FnqFQ0EXtyuHzkqpvy/16uD5R'
    b'9Fgk+KtjWb0Rh7EyJV//nj7UblwTe7woGgosFa6+ueyJQ2+dFXGLurplvZm9UdDDD3Y7+L76VbnRmtEHDU9d24KzRtSPL6z/7mUg'
    b'Unb3vZk+1lR3zZIae1YA5MFNShDMnmk8ifE7IRE6bg4jDenvmFauMOG/MCMxMYWur5VOmLCFe4DcEjlGzVanp/9wNXv6DW1o7WUp'
    b't9v4KwIwXy3aHaLIFE0o+FiWs4sAWszbCS7Yny7dRdm80nXAbSY5MCvWWZdvqvJ3YfuAB+6yy1cPRP+vo6VdXqVWP4uvK0bf8w9d'
    b'0MgkNsKA9llXuwzevnfTD88U3iVGxkrH0fzIOYewIAINCTO7khzDrwk7TW8g1OOgg1bSB0IKq4NY8u+t6Ca8qi7jPVRYeu9XIaC5'
    b'U285w3O+a4D90GD6Yrsjpk1VI3WR51aCwOEuEy1yccwa9ifGA+b27iZJO/NA28/1HNH6LHZoYUgFGSZ1b/A7BbxQGH1PtS67wCmH'
    b'DhKCfg2sEDybh8PCRifdbn4XalUUtn9xifzo4baeH21ZrirMNcegYTnwoS2OkZ/lCaic1MZQE3ZC2adrkox/3JaJM0aPNYZWDXyU'
    b'l6CGEzMkIbpiQ6+JtfgwQ/UyZMjqtoN7BJ+i3WmL2c/6jgV+miz2lXTh06vlahFEkDkeuWudKyHWUdBAk3fjljil15RzMJgEhbCP'
    b'01no8c6Qud9671HB8dD6KcQxvUmTVWEdRQfrj1v6rTSLvd4nZeVGMAi+oAocdpj4hxv5t437Lc7tkX2J3spLPrdC4cPRqS/TZ5wt'
    b'3kmdjHGwRVVhxBdVZB2A1H9lgrJM+xGWEQe71t52/lm3lAaCyCdRBmmPWa9yem+3NaEoeA9B/iH+/OFOwVFBdy7Kew7R/QXrTLCG'
    b'uDJIwctupWrSktyPTVAdG1sO8N+A3yJykr8Kzmj2D0m909MYQgNPa/iWAy5LxBO3bMijkfmRYjgl8TI/F/ocs5zdZZ0IIJ0zSd68'
    b'iGuGuXRw/+kiVotGqwhn+jXWCZcwnzz9AUbNPyAhzlKKQWsRPjMT06vBtrAp8OxbKhRYAW0E5xs26ktVxeM89hFwJR6/G7jo+YoJ'
    b'jhK7hxF+3ZmQDK0fEm7TwmP8xQRbi+J1t1Tp0R0qn2tb12emTSOjQPkZopODRiID+cob9yQuTi4KyNM8QD52+Awc/YUWvZYa1WFb'
    b'GFwaTh8KhVMqm1O5BTM+EoHK8Kpm2SP4iUOMhqXTuCiKvyXrIhcWLiTNfPZ3ZsytkiOqjT6kOg7ALL3CeWwPz52XJDpx3U6dGosq'
    b'oexSPbO5dAUL/ErSkyC+suBsJi9r4zLokqZc/5358ZngSfxD1kvQbU1LgNnSXlagYm/C8lWUMT0mRT9FF1qHJ02a2pjOZjeJIUvp'
    b'O/VNtl0JrJ1ypShT6y+r04W3jIQnLQ+ZzGyWYjw5GpU8Vo4Kw11GRL7e3NLaiiP4Ln0tYJ+wJyl8jmGTP647AA05ScqqKP91C1Jy'
    b'ey1ItqKkJsFBvpxyt0vJdYBSRs1OtMTKEs8urxe5jtY7/hOJ1jsrPTJ8oKxY+gfi92IanJBTipCtwBpTUMt/ac82RgRyasdN2aKp'
    b'lkZeOv6HHBCOTilDQhmZ4gUdTzNjrWQQq8s7s0wxr8MR8bMFDE6ut/L+FYMMrf/jmhOsiWAGO16c5tuO1r7ryAtSZKKi49UzKYwh'
    b'wru9N7aDyE4lZ3bMFkfjSfn2R/rR7N6TP7srsutlKgzoHxT8jzR8HMOn7rl4LrAfft75QUsL4tDxL7cfMiZlLAkFz+aq8ATFZ0ki'
    b'NekmSEG0+ZLObeB0j93yiufH6RoeRLuDWCnfJhg0pH+WtlWwyadA1jeDmV12VHNRRABOkIRhf7hxir69SULPlz944N2mpXs4XV7u'
    b'ULDAGlwNZnSyBxQAhy26DxE9+YdKBDabBv7IaiJXk3D4QGCBhj6yywQ/OBOXXhxrkWGXD2/IEjYE6N9lI7HS/Qui3m9ds1JDuNru'
    b'S3nXPA53mkP3jIsT7xwuwG5Vh1LKzl2ZEvLiyeg03hfmWPOpN7VM/RoaH5Yosi+/QN/ETh15Bzbd/dk57nfDxH6iZwYzKCTEqbET'
    b'BOzMp3CQ9wb/Uaj8QQ5zZHC8nU8QTL7tOYtAVbzz9LBEaGl+eTRYPGhxUBYXAb/qzuXDOZHIjWYNQ3v1JeT4tRILNmXwFLogcf7x'
    b'fS/RFD0ArWJfHULZ9jle7vW6KN1/9U+WF2LBrXL1K9d5xvle8BKyUtC+lhCyfb+jvQvALcWk+Nn1hjQe0p1sP/nzKv8qgLyiXguL'
    b'QXuUoUdfSFPN/YDDrJyVcT8FCKQabd2FQ7MbxXA5WB2z9e++Y70gK6jVpm8sBlzGn+Jz6+F08yuQMEGB5lbFrWydcUD+Qe+Uu5e0'
    b'uMssZZSHQffuCozJve08YCTp24ib3TesZpShxTdtB8pabsADB5g/9ARVAcXZmHpkHYb6c2vG0Qj6CuCJwV/GeK8utFW7jqCiudxk'
    b'LBJiUAht0+S2xg7hvdy+OayKxV2Iokbs1Y8Eor1wn1Gdq9FpLc7jQDCWcjtmH8mXW2czVcuKKjFflt5aglPafEpA6T7FYjfvxcuK'
    b'3szLWcW2R+iLZG2wufAz+GDn+U77cjsg1t4+NwCuqadsblENPANCEv+obUltalgfUzwPaA9+eT25nij4l8I457Z/6ZggNrOtqymF'
    b'VELM7oCtaCeic5EHEv9E8X+QrvPlJH9if8pW1mnb8NP+NP8uC+pz2K59MvyjQs8nACXpzFpk1FEjIyEzNfbWTqee3rpvH6c60nuV'
    b'qkdcXqchbGohmBQHHrOGKFfSoamdkOmglzli1jP9tk757pX13BxCSs/RwMAYStAepm4wUCyRiTb1vbwdzbsJ8U2TWV01wmP3AsAf'
    b'ew+Uw4A0dsFxshJedSj9S9kEUnBJ8qklSa4BzD9bqzLp5+1M45PRlgq8ni9AdjdyKCrkXGzUE2L5rBGO8Vfv0613ZTnMqi859LBL'
    b'CbEiuVsp5UcCMsVlWwHuxhcjJaA7fKgjh10BXV1R+h6MiEtko2NGYZtWAO5tP7EehPLP71DqtiSo8kgkh4WHKuIRl+nlZACpKZ5j'
    b'hjmE0Z52qJtx+Phps3UqoMcp9j3sw5brkYFc7QFamGMl7Y4xcgW2FOxfeWXEBDMklD+y/zOw1YBoteAMlwsq1kxl9330mqKyD2Cl'
    b'LyUSeugfQytFFRtcqxT6hWSsR+42vaOZh0Fo+bVcEpjHxg1unxBX4FhtWF1c+cqv2VT9DKYqzm+TgopONhuxwoB6SeycE92JIVAm'
    b'MlUEmQCE8pNCBk/GMlD3U/ICdfN8DCEDnkVlWDWPWcqxO4ksvGo5rknOou4dUL4zM7Awk7eXRArTxsCiU/5Fxi9plaJ4+wAyUd4S'
    b'nvCZ2kKGcGdLZ9P+0OYNqB+nWRgy13bzSV/+1UJBrE4f4PAi1UZzyxiLeNKyKYeLLevKLo5Z4sF1/cBrhlNqOTbTtfF2eMbltYiL'
    b'bS71AfiJMWLC01vf5+581bSui3zVHlXyWY8TlI2YRf4DWXJH1W6k93r5DHkktHCR1bF0loJtrIy+3RkMB0xJ/KsR8cg0VVbck6Dd'
    b'JlVY8ZtDxz08h83tYemNr5f/WRE300S/mqFA2fKIDK3QDKEw9PRzzmyfIS78+GnraXQTPm0+Xt12n7Sr99wC21kZD1+b3ikcaR6r'
    b'5ht3+kN0NNMy/iqeyGcmwUbzwxO7D457XNttJOw4iOmxWSfLQLO4qC+uO7ake1uHGstCtSc3bQkejXGPUB2/cj5mNqKJaqa9XveF'
    b'Ullr4TRrbg3Y9cMF+kJJAsndcIKT9XLJDHHzgnOjtYEMb8gzUfRUrziKvm4Fwf11YFM+WEV7zl/GPwVT2jO/0/xhaPHPkuk5qFsF'
    b'hfyj7cwY0zW4hxrd/q/fUJhxoRKQX2+F/+2cBsjx8TeCemcFjxotDXRasNDKf48BdWLnCgnE7WU5abjIKdzSSRSMcLCxx34zVp3L'
    b'3yjM5RgaymTam+d396mI5T77KlN+Glx202HOIZz1LvERpdaTVc5zWNJ/3WfdR0IfAEFNVhfnpNkeMemmQrNrWGA5HRNgCly1z/ht'
    b'q6u6KbnZ4dO8gqQhNW9aAuraQfczJAvRFcuF2eWL1hI8DEuHSdOvikAIVjnUh/U/Gs5Q6lr/wAtJ3GHep1rwucUZdj8yXfBXzDpX'
    b'NouWmghyROC38gnR3ZAkIBttYwxIboKy6eDgxQDhrRlr4W5EDg3qB7oSqJpkYoEWAK/dT4yEwCdwRHz05RP67UJtp+5556N25T+P'
    b'DnqHt/aN3NZ7MSgbsvKJjAgpIwKxJ+FVFSl0ss3jnHGsIe8P/h7cmUT2L1Mtqf8uFL5Ya7ZAwmd64e0JH0c7fPhf4eOtgTRClBpt'
    b'0pmls67IlrUQxGjAWiLyBACtE2JAor6a0EHiqcKZTOGs94OBJWw/0QoUcdSfHzD39Q/DWycIF/IEsv0j8U065W92X5ZwiLyrKxNf'
    b'MtrT7Wml6TJCPADPi7GYqG/Klw5aNtHFPFTSXqVMHvUU99G338RSRmCnNAtB+0GuHQLbnqfNIwKNfitfvBfgz1Y88kA8RcVg+a8K'
    b'T57IPz2xpNpvgs+74JTGaXpfS0M8wJ22ld4wV4yYNswM91voSUBiRr0JJ/7azhqM4AKOT2XEIZQEdYOx3Y1j1pIUknOkdP33b8+y'
    b'AQfKIDa16+E3bIeNuVsyL9gGyGGED61HDPZIDVn/1yfN7Fsdny/zG9MIk3LOS0my3DxgAcBVQztx+hvalONqk6+n1IsvDXdHMx08'
    b'boKdjy56saY9lel65MbcdAFIN+zlKD/Xeoiic6pSkkPbPzF8iwetWOCCbJdCNEJqQ2yoisL7q2FXNC462haOJtQ17niUiaBcW8Gf'
    b'qGd7WrZzjAKtsjYlgH+KLK0vSNVqiffN8Tv4zTOkV4aPAeQU12XaAvEYROO55BKAVFu1ygzUlAXvRQxMnFPJPjl+T90TmsZ/XOHq'
    b'FNFQxBxepphxZAWvA0eI8miG6TWuF3cu0HbiJQrYSvGVm5JGtmhPR3ety/LvJ/WEehk1TEBEsyTtHLCeHI+k4IGakXozC23aGECP'
    b'73wgNsxGKIcu5qroNLWUYq6NJOEb+hJIncx5VTt46MzqRoAiaVx3FT5sZJfvev1PGFcRFV3Jk7hktgMGuNE9/Jl8ADlVJdbk1xme'
    b'wBbNRqxFgK9XOIDrvC71VoOhmBhQkNJaYWVeDOmMnKKXqUkts2YvQ2kWleEWy1PYGqs8wrqj8oeCZq3yE8fQvqpA4Nr4iPTBW7FI'
    b'zlddmKAw+adnoKk6M47Z6CZwwPUX1BEcfi7VHXlzvwQkLExfslquTtJBZvP2Lh/ZmEqIRR54N9IBKox3la5TnhcM9RgQe3JrLPNk'
    b'LOE92U0ynUudAfqkrLvaXRpZfB3//eeKNmyltX5xixomWAq87YlvUyb6Evl9SRMaq4+/6it0z4oE5eZEfqy/+UWwbY0IpgVKUPNF'
    b'LQt/Zbi++eWaQbpkDtq1Z6yJMQU348a8whJK0w9jq2urh+KwIG//heLvel5PF40OZvnnJlcvhvq+N6HI5+tosSvC28lsKVZF2NrT'
    b'Eikus2IVhQm6XI9sBwB3OcSbE/zuc2IRu8znIW4Bi+Opsgzq9NSbaC8LZYzZ4Cfdn0qmckhDi3kxqgx+111KZjIMMGL3jvox5YOG'
    b'3B4ABlZOZ9jlpV3F751S5EJ5gS0OhxIOD0+5hqQQ2aAVZmD09E3MOQdrQlZx0t9066UJLecESr6Sbtu7hwm8UCVyDMbM5M58l4z2'
    b'7gQG3NTx9VUfetWKENQlvqlbtYyFz8Ddq/m6lOjO1bA9kdjPdcJRJ2C4rMgsv3ewL5I3PSZIZ7PQ+2e0Q0rUHBQ3jceCsBdxfz8c'
    b'BmMuu8VZYw8zWgr9S50YdCRND8VNYfDuHise7AG+Fl9Z0GgbZqKPD5l/xlpm5KmH6VcL6kEyHu7/PnISIYmw2F9ADwkhh5f5CIjn'
    b'AfhCksgJF6pyCxJcpHGFLwJlMOYm19b1VJJb0UrKYXKwEx8PHOMIzUZqyAPl5llneU0W+86lW7y8cR6k7G2kk4b9iUChduucKrdw'
    b'rITPgIzPa8gFdsWn5B2EdnJYKqTTB4DE+yMRQz/aMICM2vW/daNeGES8YRhjRorkRLsdA1SZ88UfnlkW4xU9Xv6irFrlibVLPQK5'
    b'tnGXeXQG7l8q4hamaLhzPsANwCtJzA6X1mkrs8I09G5VoVJ3ZIwYy8iB6CHuTdUMo+LDuzwOXo6JBMGvOy1ZtdqGq8kHmNYvfZLC'
    b'9iXkIw2MmK8nWr1FLVr42i3SrcnxtMgvOteb1lwO8Hha9WV2oSRqfNEsFqDcWBqeFEvSeBv7D7vagVF5ZwymAjHSJmRpE1WzuwVW'
    b'W3MuJ6Jc2RogOkLwE8Ai5oNZVgjxLXAWSJIZeTjmZ0S3eNkTMgub3rvIBtY1OkUfQWvsBPjfuVHF1/5/6CirVB1cyrrrJ4LYyXrR'
    b'1HhGNCHtPgH2XxqGfzfA2aYOH/KdPoqYKYkqO6ptl3q+5VlIidvFNxnBPpHHm7QAr27sn1gbmbKipIZw9YW2zMVps60N7QVJr+Xr'
    b'TERBefujEH3OKuOblEc2cCyKEfSs5zKh4EjrWye1CE6xA1iUeK8qX+28rwnQb85wRMZBcVbfQOze0aITyMAjfOUQMD7NNnvN8uKe'
    b'NUG5UgnJOHJYXo/vGRYbW5z0W3+NZVnnCDswLQTU/ZmP7NKW9M09NVA3l0LxWxNX/YhIa0w89uXJf8dA60W/rA0dzCNhEAIciK/h'
    b'Fiy9aDHBPDrC0MQgacFnSY1NHcH2HSQqNWk+NB7vo8SUaf3OF5WGCHj7ILM6iGMBs4m5jhV5Ud6CfSOwUpRAn2LINMk0EVEyoMbg'
    b'IE57QPUgezYVaPUedRUcIrmaVMvHRbGInOoSRHjem29/CSzORkE/WoOeSbORljbhdbe4j/ZujXlNirT3nSFtVSpdoPt9WEkNZcB3'
    b'hvdy9tnFfYNzNdbLLnYcgdROIIkcjzs4GzVMW1fw8rjX/QwQbq8CimhtQ1TAUw57j44pgmbvRLnSTIuGQvdaAiEtjWOCvZVu19s4'
    b'H/HVMvWXNcG8Vkfd+6Rl7XXZzNLOxIK/HwbnCLeFzRDyj6p4DGQE/n8Mv+OekSkzr/mDhm8nrWLQgi270tKVe9e6IbbXBHpBGZR3'
    b'FiZk0QjHMKMCLkory2rDv6peTRyAjsWobXVMAjxb8PmH6XpELYw8vGmneMLVAbZ7+ZfhJw/Ady1LV+adO0CYugA3lg4/a7yeVE+C'
    b'M1gq1kqhJ8OIKkycmnP2p41WRkPWvqiB9GDNBQykQ+lYN4E0f3kWLkmP1vdx0ZCBZsu4IyrcCZbwfpulHUYrtis/77z19qiRGysk'
    b'mvab/b1Zp3esNJ5uw4fyP0PV5Ax3f1pfipgxH1AxgMRMAdlGzM+bMlJQSmj//v2N1aOhaK9LnMffS0i9klDwtn1WlxgUxEY9wkze'
    b'G6BWa8aa7o2xxSF0xKwhwvCW15ny/VUaJeY6QlTr6QdmHdJaBq23sMnph4pjEWw9fySFSpMx9q14cUlzuOXC/FOWt9VQgg3Kw5vQ'
    b'Ua8aqEY1s3qcSh11E2imEm6Zp6DTxx1tWuJ79+mQlBIuo3L6DEuIIZH7yTBj+1z84OYiNc3XGpsIJYQUl/3+QMPoojZ+G9ZnbTOg'
    b'Wjd0ezOysCYcv+cm9V+xKZPxbHy9h5dwDzFG6fTVtGg4wiUqtPbWW0Z7iO90U6GgN2tnuZRCWHz03Z8WM5W4FQRqJryibiNRKadM'
    b'KPKpuVqS11XgC6oDOYqN7ufaxBgD6mUI6wgyZkWsgoC9meOF+2ycO2CA6B1Hn0qOy5phRbxzn13JX0EsMUax16fffBC/b7Dioult'
    b'lwUBYJUSgkVdemr1/natGTeCPqNqBRVTQ+mStvyT+7jmvpSD7WfYONoeNzlFHKRiQlcY0kXRBujeUetIj3KDGoO+KhsFCvDZjz5U'
    b'lW3S7td/wZ+XhARukySYV0FzuzEb+ApdyvfUvINQn8A9V+qzhep3avXtvC1B+hHf0tM8r2cO7QV1+IvBx17YKB2ozAaWXy7AT6Pa'
    b'9V9zrPEjdJPh6SAg/OT4Jzf5YTMfOvkh32b1BwU/WGFntkHuFccwChsUIMLSCvRFReyzTzUiZBSa8FVfIvb85UDiN/iTmFllKWCb'
    b'ysLFq1ERxiVSXqGRjdr2Me0sEn+rUWiJ5ZCBM1C88+riTqvlK6xPOD9Ln71C2yhRVbGyp4PCTqDNY2eCnxVgMobhratAVvBKHP0x'
    b'scUJgwSBH+E32GLAI4PjIi24wm+XP+ReG0lUXNDRaMYF594H5El0qzNJOouJC+V1KPzB0OdIO9CuWrnmXxTIfBBqgoj/+5BcmO+c'
    b'vPwyH8O1nymDyDncT3jKhMeZSpiwyTjDTt/KN0t8sFLrK9bk/R/YhtQ89BLbJ81Ay8V33uY3TlVTiPnakslzxgFFXcwUCuH66M+5'
    b'cX5fF8Pft6IYgBK38+DFeKfDEtJ+ObiTxLKCVZoXchgTNTyYkFfFvUMC/TD+I72sYwXOuLuAs8xWUQOlwdPoX8sqPn0wTKAXSiIm'
    b'EY6Fd8joZYCVrLXeUqEaPZkoBgbtDujVLUXTm2NxjBpeUyw5JSQZhFsazJ58CEoaGoKN3qWDyj96tPx3nNAD1NMsLo3Lo+5VnqqT'
    b'LLQYnJ8mne092mQvWnoZ1VyQV3Pjl5gAm2tDNS6qfrWhsC0VBw2IwhlmvEzIoD078KtLfmPRYGix+C4AKh+4wurzLs6ugofPruVZ'
    b'BpDk/lWbyR6NrSGNxDyvr1RINYqnfFlCo+OH8j6TaZEV+C6wvcDDyUibq3vtKW6jIeMw6tbvjet9aztxwQHQkLMU80CIWtb2WyFS'
    b'nYo83HtRb+HUgZ6ehYQ0AEjNc6ggXdhJrjBGa2aSvPNpf3mHodFvEPOJXU6yYkkG3YvpzsOg62Gcdd14Lm0B5I6feIsB+V5NSXOV'
    b'TJ22YO7QGenhVv0YqGfMbMoeoyEhEzeoEg0n3HYddNnGijR2z7qM73wt9ruwtIDQIAhHUdzziLKowEyYIbOHwjCSadXooxz30wo6'
    b'RJCoXEuK0E+svTdCrIaaPU4Q0ZrgfM2rcrY7tiE4oM0HTvAWPfArV97ySz4DF/hfZuX2gp0OlQHn2SvSMw9GO3FF5b/OGwgq/Hmq'
    b'M+u4wmApXCkVutDn2q+3qGp1NucnlPGIYxm5KiISjgaT2CG+yy4gK8RsiEuWuqxcPvAI3v0Pjo2tEYPo6ssmGVP/71rCjChJ4dvT'
    b'rS4HwM+ILR+rjHSY78fbxIgliNZFZ2hZSu1Mrdtvp3Mg86geLuQ9gpK0Po9KlEYWFni0oqihqLcU/eu+7+AYEvFaDpt1uaclgbxN'
    b'snZPEVvzFjPQ1MV7n0pJjxw2q/dkWXNHRLm5FSV8BQDoMUTvo97XLPGdpHlPoQunHH9wCeZPC0+WL7TjaXtif1vXBsRpEZfbzkBC'
    b'pU19bmQDM0u2YgR4+nBD7Pu641Ay0ueE5NON8SPvzyPRGk1IpnDQ6xVByLOUGpuQys2C1aPW4kD35ULxOAWaEN1V73QZEHZsukWR'
    b'mPtC+yYtf1bp0rVzbDLjHtlIs2PITC5YUcefac1P/7gokCwZo2CxSR9XdF2hbB+hjxKWghPXTCip0B/YucWzEDdEyUudUrSZP3zw'
    b'2oWehtVTOAUsu6YiMahkcS4TliGJWlAM3jpKjKSgcCoXmnXyalP8CIwUIxAp40iUWp1MJrZ2TTrpD1s4nWrn8O+hzAjY+GRDElMO'
    b'vxy2xX9yvvqytsFrS0fZBt39GHA8T/vCtTFKJwoaKWkU3pD4hKV7wK5zdluxyWyod2qExC4qZzZRPShBbQz0PkE3VT2EH2vOPwsw'
    b'587MSO4GxfKge8PU1mdNVF+ytSEjlCQstsqiQhHNUak0GR14tSBydJdnf0RsZlvAjyNyKjnCauFSg2JtcVSMf9jHsVZXYQtBMcim'
    b'bivajt4wQFp3ygCr5k3uyW4d09LVkqj8xd6bgTjPUJik4OETEsbh98llvqsWAuKc8xB/w7suS0JT6zNKtZBCnVCNer557Qpu/uko'
    b'7TJnaj5HxeBT9DOcjnJj+zA9o1Clq6qoWAogvjo4I8DEoProyTqTx1zsfyKCPRcbE5NW1Rl+eaqfGbEKFmDo+a6WUqYdev4bN+ho'
    b'hRPqarpz5l3y3WEfgBReE7NPUjvAcZDN8yEkZ6Nuta/rm9eNJ2FCytdb9M2PaOeR9LybgY7cKKfkzRb6kHXjKO6PNMb5WTDQwc14'
    b'ZQ1JUasqa4hEq8RnmXnJjqcjGX1b0j/BmslxrmPFTMySYLSvrSjaqkqOFrds0ZoUYStBaeg0SCOT8Wcw1CcL7KvDZCOSyYAmXn5Z'
    b'3DWWiNzlvah8feXlrtRI14sCQjv7cpSSeflHhdqBknUnMzBx42EPmBYg3k5gDwAuZ4GomNLhUpYcAg7LIylfLC1iV28lKBP0/rBi'
    b'uyGowgISRktg1d4coWM5jt/U1HueZLZeBUN+Vsyt5qwa3chHG9+nWL94NnIq2ZNg4sU096Z2J1J/VliIYMY9kTNDKJYtkYlT6l+x'
    b'nlILRZ/Hgcdm4+K8Dwntr3n+t6czUa88WDpwkVkuwSFAYwBJMkxnlWfo2IRkbHAGLXeDsrYcZMaUbp+V7YH6OlzWnl0A0mt37lZu'
    b'aVR92/dhw+lGPKMwSbkMdHXQobGjOKKHHm9kyFbeQoOia1Q2N7VJEYTF0wtkJ6GmeGHvS0hy0HOoVEOx0rdYZIHcqe0HPl3VLY5C'
    b'bY+8Hgo7Nlxnk/Oszg3Hl8k8PMvII5FOXrUI8HOX7Ar5ronqMPFGkMd3s7uApJ/jJ+8CEcykPB5NgQE79lCc+dYULquLCfnsod2+'
    b'MeAv1QwBC/Qtj5Gn6K8uJqEeXn+/Xer3QngULeQCocNjWW7WOZCZudmlOZUabPrq+BwUpDjOX4JMFRMsdIqvcfnOrtZn/6Qfgr9g'
    b'mIEguXW6XPYo4+Fr/bCeP0yHR7XEoMuHX06NB29Ec0ULC5k+/5aYryT4Y8i3WXC7ZRT8Opkv42Cd70xBgyVYsSrIbLTYF8zDjqvl'
    b'V0NA0mj88Alw9aXQRYBJx7yXojvzQ0NmxCU4iyxpm81yBP2selkiJCFo3uI+fMDWNgbEPkT5Ay3A/Pm6THfDdsV0NDJGEK7d56sq'
    b'hhSCk4A65F699sKmOxpdNeC53WNyf0KrhUZk2MLVdxWIJWB4pJku0PVdvDAxBmTZbqeS5hdxTF2NnuMq045o9RDc80SaQZY3vpO+'
    b'n8LkiPqfllkNsOAsgX1ecEa6UEuLs9wdIH4GYgaWzvCVo4WEjD6WClBZGoDuM2W+2pT+koKxHOifMyBMb6i/gniMGXMYUxYHQCIK'
    b'QFoCzbQagvAYzrJM62LVcvgmKbRlDD+7jh+/u49m9fTNIf/CUhX7P0cPFaO5YGOOWbr/ypDYGoO1Gsn2gBSETCCiJQD9iIqrh0Gr'
    b'kWZkj9frwaktiRZhqyMfDszybax9dbQ7X6WVNb4dCMEOIzkJveYYKTl3OBagryuRyAlup7PVaiOaDS/3WaLDko6PzJMB2+dGvd36'
    b'9FxVFqHkdl7ZYABZp3lD18WotLTn/XWRwyVRkiblWNcUqeV9C9xa/9mjj+anDfqN/WgraWPfz+/pRmBbHFqLb2kyaVCFWW6rkouU'
    b'X4V+wj1RQIyv+fLaAcnpoAHdg9m9cSb1SWzbq6OKjK/OhVeVYVrorv+K1g8ZDquGQs+HSR5K5IMnZQb/n9fxZop6TFGmIeygBDPI'
    b'jr6NGVgXbpSn8wGRMjbnFiSp9NgIgpyraa8Bxw4QwxCncuajb8R0J6Byv7Bm5wh9ttT5Okjfg0A4IpHMEWVYVdcz/Xct8aaUxk/O'
    b'zNA+CnYKWOxbcHagOUAcaEYn09DUJ3x8GXER+9RIiWmtKP5J+d/X7l2YfnRuuRgsawRZQ4YKMLP3HH9JzStSxP7mtFCmASdKshXL'
    b'GgWm9lAjR/ZFGb8fvGAINh21r8l+FuK3do7ZOd/psCMjjg8fHzJdR5ne2fe42Qn1vn7vLj2mMsTphU+md+SZ2NlPZvW0lAHKrQ21'
    b'IB6iIh+w59E='
)
def _load_friends() -> None:
    import base64 as _b64
    import hashlib as _hl
    import hmac as _hm
    import zlib as _zl
    blob = _FRIENDS_BLOB
    if isinstance(blob, (bytes, bytearray)):
        encoded = bytes(blob)
    elif isinstance(blob, str):
        encoded = blob.encode('ascii')
    else:
        parts = []
        for part in blob:
            if isinstance(part, str):
                parts.append(part.encode('ascii'))
            elif isinstance(part, (bytes, bytearray)):
                parts.append(bytes(part))
            elif isinstance(part, int):
                parts.append(bytes((part,)))
            else:
                raise TypeError('Invalid friends blob segment: ' + type(part).__name__)
        encoded = b''.join(parts)
    raw = _b64.b64decode(encoded)
    seed, tag, ct = raw[:16], raw[16:32], raw[32:]
    k = _hl.sha256(b'BetterParty.fr.v2' + seed).digest()
    if not _hm.compare_digest(_hm.new(k, ct, _hl.sha256).digest()[:16], tag):
        raise RuntimeError('friends module corrupted')
    ks = bytearray()
    c = 0
    while len(ks) < len(ct):
        ks += _hm.new(k, c.to_bytes(4, 'big'), _hl.sha256).digest()
        c += 1
    src = _zl.decompress(bytes(x ^ y for x, y in zip(ct, ks))).decode('utf-8')
    exec(compile(src, '<friends>', 'exec'), globals())


class _FRStub:
    """Fallback used when the friends module cannot be loaded."""
    inbox: list = []
    requests: list = []

def _fr_auto_greet_enabled() -> bool: return False  # noqa: E704
def _fr_open_profile(_acc: Any) -> None: pass  # noqa: E704
def _fr_open_inbox_impl() -> None: pass  # noqa: E704 — overridden by friends module
# Note: _fr_open_inbox is NOT defined here on purpose — it is set after _load_friends()
def _fr_start() -> None: pass  # noqa: E704
def _fr_stop() -> None: pass  # noqa: E704
def _fr_check_update() -> None: pass  # noqa: E704
def _fr_get_nick(_acc: str) -> str: return ''  # noqa: E704
def _fr_set_nick(_acc: str, _nick: str) -> None: pass  # noqa: E704
def _fr_make_tabs(_win: Any, _root: Any, _x: float, _y: float, _pal: Any) -> None: pass  # noqa: E704
def _fr_render(_win: Any, _force: bool = False) -> None: pass  # noqa: E704
def _fr_restyle(_win: Any, _pal: Any) -> None: pass  # noqa: E704
def _fr_party_tick(_win: Any) -> None: pass  # noqa: E704
_FR: Any = _FRStub()

try:
    _load_friends()
    # After exec(), the friends module will have defined _fr_open_inbox in
    # globals.  Save it as _fr_open_inbox_impl so our wrapper can call it.
    _globals = globals()
    _loaded = _globals.get('_fr_open_inbox')
    if callable(_loaded) and _loaded is not _fr_open_inbox_impl:
        _fr_open_inbox_impl = _loaded  # type: ignore[assignment]
    del _globals, _loaded
except Exception:
    _print_exception('BetterParty: friends module failed to load '
                     '(friends features disabled)')

# The friends module ships with the updater disabled (Nizar's local build);
# the main release keeps GitHub auto-update on so everybody gets new versions.
_FR_UPDATE_REPO = (
    'https://github.com/DrapBS/EPW/releases/latest/download/'
    'Enhanced_PartyWindow.py')


def _fr_set_notice(party: Any, text: str) -> None:
    """Keep Friends empty-state notices inside the roster panel."""
    width = max(80.0, float(party.ROSTER_W - 32))
    wrap = globals().get('_fr_wrap')
    lines = (wrap(text, width * 0.6, 0.6)
             if text and callable(wrap) else ([text] if text else []))
    bui.textwidget(
        edit=party._empty_ros, text='\n'.join(lines), maxwidth=width,
        color=(1, 1, 1, 0.5 if text else 0.0))


_EPW_UPDATE_POLL_SECONDS = 10.0
_EPW_UPDATE_STATE = globals().get('_EPW_UPDATE_STATE')
if (not isinstance(_EPW_UPDATE_STATE, dict)
        or not callable(getattr(_EPW_UPDATE_STATE.get('lock'), 'acquire', None))):
    _EPW_UPDATE_STATE = {'lock': threading.Lock(), 'busy': False}
_EPW_UPDATE_TIMER = globals().get('_EPW_UPDATE_TIMER')


def _epw_version_key(value: str) -> Tuple[int, ...]:
    import re as _re
    numbers = _re.findall(r'\d+', str(value))
    return tuple(int(item) for item in numbers) if numbers else (0,)


def _fr_update_tick() -> None:
    global _EPW_UPDATE_TIMER
    _EPW_UPDATE_TIMER = None
    _fr_check_update()


def _fr_check_update() -> None:
    """Check at launch and every ten seconds; live-reload newer versions."""
    global _EPW_UPDATE_TIMER
    state = _EPW_UPDATE_STATE
    if _EPW_UPDATE_TIMER is None:
        try:
            _EPW_UPDATE_TIMER = babase.AppTimer(
                _EPW_UPDATE_POLL_SECONDS, _fr_update_tick)
        except Exception:
            _print_exception('Updater: could not schedule next check')

    if not _FR_UPDATE_REPO:
        return
    with state['lock']:
        if state['busy']:
            return
        state['busy'] = True

    def _finish() -> None:
        with state['lock']:
            state['busy'] = False

    def _worker() -> None:
        import inspect as _inspect
        import os as _os
        import re as _re
        import sys as _sys
        import tempfile as _tempfile
        import time as _time
        import urllib.request as _urlrequest

        update_queued = False
        try:
            plugin_cls = globals().get('BetterPartyPlugin')
            module_name = getattr(plugin_cls, '__module__', None)
            module = _sys.modules.get(module_name) if module_name else None
            install_path = globals().get('__file__')
            if module is not None:
                install_path = getattr(module, '__file__', None) or install_path
            if not install_path and plugin_cls is not None:
                install_path = _inspect.getfile(plugin_cls)
            if not install_path or not _os.path.isfile(install_path):
                raise RuntimeError('Cannot resolve the installed plugin file')
            install_path = _os.path.abspath(install_path)

            separator = '&' if '?' in _FR_UPDATE_REPO else '?'
            check_url = (_FR_UPDATE_REPO + separator + 'epw_check='
                         + str(_time.time_ns()))
            check_request = _urlrequest.Request(
                check_url,
                headers={'User-Agent': 'EPW-Updater/3.25',
                         'Cache-Control': 'no-cache',
                         'Range': 'bytes=0-8191'})
            with _urlrequest.urlopen(check_request, timeout=12) as response:
                status = getattr(response, 'status', 200)
                if status not in (200, 206):
                    raise RuntimeError(
                        'GitHub returned HTTP ' + str(status))
                version_payload = response.read(8192)
            if not version_payload:
                raise RuntimeError('Version check returned an empty response')
            version_src = version_payload.decode('utf-8', 'ignore')
            match = _re.search(
                r"^__version__\s*=\s*['\"]([^'\"]+)['\"]",
                version_src, _re.MULTILINE)
            if match is None:
                raise RuntimeError('Version check could not find __version__')
            new_version = match.group(1).strip()
            current_version = str(globals().get('__version__', '0')).strip()
            _LOGGER.info(
                'Updater: remote version %s; installed version %s',
                new_version, current_version)
            if (_epw_version_key(new_version)
                    <= _epw_version_key(current_version)):
                return

            download_url = (_FR_UPDATE_REPO + separator + 'epw_download='
                            + str(_time.time_ns()))
            download_request = _urlrequest.Request(
                download_url,
                headers={'User-Agent': 'EPW-Updater/3.25',
                         'Cache-Control': 'no-cache'})
            with _urlrequest.urlopen(download_request, timeout=12) as response:
                status = getattr(response, 'status', 200)
                if status != 200:
                    raise RuntimeError(
                        'GitHub returned HTTP ' + str(status))
                payload = response.read(2 * 1024 * 1024 + 1)
            if not payload or len(payload) > 2 * 1024 * 1024:
                raise RuntimeError('Downloaded file is empty or too large')
            new_src = payload.decode('utf-8')
            download_match = _re.search(
                r"^__version__\s*=\s*['\"]([^'\"]+)['\"]",
                new_src, _re.MULTILINE)
            if download_match is None:
                raise RuntimeError('Downloaded script has no __version__')
            downloaded_version = download_match.group(1).strip()
            if downloaded_version != new_version:
                raise RuntimeError(
                    'Downloaded version changed during update check')

            compile(new_src, install_path, 'exec')
            folder = _os.path.dirname(install_path)
            fd, temp_path = _tempfile.mkstemp(
                prefix='.epw_update_', suffix='.tmp', dir=folder)
            try:
                with _os.fdopen(fd, 'w', encoding='utf-8', newline='') as out:
                    out.write(new_src)
                    out.flush()
                    _os.fsync(out.fileno())
                _os.replace(temp_path, install_path)
            except Exception:
                try:
                    _os.remove(temp_path)
                except OSError:
                    pass
                raise

            def _apply_live() -> None:
                try:
                    _hot_reload()
                    if str(globals().get('__version__', '')) != new_version:
                        raise RuntimeError('Live reload did not activate update')
                    _LOGGER.info('Updater: applied %s live', new_version)
                except Exception:
                    _print_exception('Updater: live reload failed')
                    try:
                        bui.screenmessage(_T('up_failed'),
                                          color=(1, 0.5, 0.3))
                    except Exception:
                        pass
                finally:
                    _finish()

            babase.pushcall(_apply_live, from_other_thread=True)
            update_queued = True
        except Exception:
            _print_exception('Updater: check failed')
        finally:
            if not update_queued:
                _finish()

    try:
        threading.Thread(
            target=_worker, name='EPW-Updater', daemon=True).start()
        _LOGGER.info('Updater: check started')
    except Exception:
        _finish()
        _print_exception('Updater: could not start update worker')


def _fr_install_diag() -> None:
    """Log once per distinct failure why the friends sync is failing."""
    try:
        fr = globals().get('_FR')
        if fr is None or getattr(fr, '_diag_done', False):
            return
        fr._diag_done = True
        orig = fr._on_poll_fail
        seen: set = set()

        def _wrapped(res: dict) -> None:
            try:
                sig = (res.get('status'), res.get('http'), res.get('err'))
                if sig not in seen:
                    seen.add(sig)
                    _LOGGER.warning(
                        'Friends sync failed: status=%r http=%r err=%r data=%s',
                        res.get('status'), res.get('http'), res.get('err'),
                        str(res.get('data'))[:160])
            except Exception:
                _print_exception('Friends sync: diagnostic logging failed')
            orig(res)
        fr._on_poll_fail = _wrapped
    except Exception:
        _print_exception('Friends sync: could not install diagnostics')


def _fr_open_inbox() -> None:  # type: ignore[no-redef]
    """Open the inbox directly — no in-game block.

    The in-game block (screenmessage) is applied only by _fr_notify_inbox()
    which is called when a notification arrives while the player is in a game.
    Manual taps on the inbox button always open the inbox.
    """
    try:
        # Check for a pending update notification in inbox first
        update_msg = None
        try:
            for item in _FR.inbox:
                if isinstance(item, dict) and item.get('k') == 'update':
                    update_msg = item
                    break
        except Exception:
            pass
        if update_msg is not None:
            _show_update_popup(update_msg)
        else:
            _fr_open_inbox_impl()
    except Exception:
        _print_exception('BetterParty: _fr_open_inbox error')


def _fr_notify_inbox() -> None:
    """Called when a NEW notification arrives (from friends module or updater).

    If the player is currently in a game, show a screen message instead of
    opening the inbox.  If not in a game, open the inbox directly.
    """
    try:
        in_game = False
        try:
            in_game = bs.get_foreground_host_session() is not None
        except Exception:
            pass
        if in_game:
            bui.screenmessage(_T('up_newmsg'),
                              color=(0.3, 0.8, 1.0))
            try:
                bui.getsound('ding').play()
            except Exception:
                pass
        else:
            _fr_open_inbox()
    except Exception:
        _print_exception('BetterParty: _fr_notify_inbox error')


def _show_update_popup(msg: dict) -> None:
    """Show a clean update-available popup with a download+reload button."""
    try:
        version = msg.get('p', '(new)')
        file_path = msg.get('url', '')  # 'url' stores the local file path here

        W, H = 440, 240

        C_BG     = (0.10, 0.12, 0.17)
        C_HEADER = (0.14, 0.17, 0.24)
        C_GREEN  = (0.25, 0.90, 0.50)
        C_WHITE  = (1.0, 1.0, 1.0)
        C_DIM    = (0.60, 0.65, 0.75)

        win = bui.containerwidget(
            parent=bui.get_special_widget('overlay_stack'),
            size=(W, H),
            transition='in_scale',
            scale=_popup_scale() * 0.85,
            color=C_BG,
            stack_offset=(0.0, 30.0))

        def _close():
            bui.containerwidget(edit=win, transition='out_scale')

        def _istrip(x, y, w, h, color, opacity=1.0):
            bui.imagewidget(parent=win, position=(x, y), size=(w, h),
                            color=color, opacity=opacity,
                            texture=bui.gettexture('uiAtlas'))

        # Header strip
        _istrip(0, H - 48, W, 48, C_HEADER)
        _istrip(0, H - 48, W, 2, C_GREEN, opacity=0.7)

        # Star / icon
        try:
            bui.imagewidget(parent=win, position=(14, H - 42),
                            size=(34, 34),
                            texture=bui.gettexture('star'))
        except Exception:
            pass

        # Title
        bui.textwidget(parent=win,
                       position=(56, H - 42),
                       size=(W - 70, 36),
                       text=_T('up_title'),
                       scale=0.78, color=C_GREEN,
                       h_align='left', v_align='center')

        # Close
        bui.buttonwidget(parent=win,
                         position=(W - 42, H - 42),
                         size=(34, 34),
                         label='✕', button_type='square', autoselect=True,
                         color=(0.5, 0.15, 0.15), textcolor=C_WHITE,
                         on_activate_call=_close)

        # Version text
        bui.textwidget(parent=win,
                       position=(0, H - 90),
                       size=(W, 30),
                       text=_T('up_new', v=version),
                       scale=0.70, color=C_WHITE,
                       h_align='center', v_align='center')

        # Subtitle
        bui.textwidget(parent=win,
                       position=(0, H - 118),
                       size=(W, 24),
                       text=_T('up_ready'),
                       scale=0.56, color=C_DIM,
                       h_align='center', v_align='center')

        # Divider
        _istrip(20, H - 128, W - 40, 1, C_GREEN, opacity=0.15)

        def _do_download():
            """Download (already on disk at file_path) and hot-reload."""
            try:
                _close()
                bui.screenmessage(_T('up_applying'), color=(0.5, 1.0, 0.7))
                # Remove update msg from inbox
                try:
                    _FR.inbox[:] = [x for x in _FR.inbox
                                    if not (isinstance(x, dict) and
                                            x.get('k') == 'update')]
                    _fr_update_mainmenu_badge()
                except Exception:
                    pass
                # file_path is the local path the watcher already wrote to disk
                if file_path:
                    babase.pushcall(
                        lambda p=file_path: _update_download_and_reload(p),
                        from_other_thread=False)
                else:
                    _hot_reload()
            except Exception:
                _print_exception('BetterParty: update download failed')
                bui.screenmessage(_T('up_failed'),
                                  color=(1, 0.5, 0.3))

        def _open_inbox_instead():
            _close()
            _fr_open_inbox_impl()

        # Download button
        bui.buttonwidget(parent=win,
                         position=(W // 2 - 100, 24),
                         size=(200, 50),
                         label=_T('up_btn'),
                         button_type='square', autoselect=True,
                         color=(0.15, 0.55, 0.30),
                         textcolor=C_WHITE,
                         on_activate_call=_do_download)

        # "Open inbox" subtle link
        bui.textwidget(parent=win,
                       position=(0, 10),
                       size=(W, 16),
                       text=_T('up_inbox'),
                       scale=0.46, color=C_DIM,
                       h_align='center', v_align='center',
                       click_activate=True,
                       on_activate_call=_open_inbox_instead,
                       selectable=True)

    except Exception:
        _print_exception('BetterParty: _show_update_popup error')


_mainmenu_hooked = False
_mainmenu_shortcut = None
_mainmenu_badge = None


def _fr_unread_inbox_count() -> int:
    try:
        items = {(str(x.get('k', 'msg')), str(x.get('p', '')))
                 for x in _FR.inbox if isinstance(x, dict)}
        items.update(('req', str(x.get('key', ''))) for x in _FR.requests)
        return len(items)
    except Exception:
        return 0


def _fr_update_mainmenu_badge() -> None:
    try:
        if _mainmenu_badge is not None and _mainmenu_badge.exists():
            cnt = _fr_unread_inbox_count()
            bui.textwidget(edit=_mainmenu_badge,
                           text=str(cnt) if cnt > 0 else '')
    except Exception:
        pass


_MAIN_MENU_REF: Any = None


def _epw_snow_clear(window: Any) -> None:
    window._epw_snow_timer = None
    for flake in getattr(window, '_epw_snowflakes', ()):
        try:
            if flake['widget'].exists():
                flake['widget'].delete()
        except Exception:
            _print_exception('Snowfall cleanup failed')
    window._epw_snowflakes = []


def _epw_snow_start(window: Any, *, main_menu: bool = False) -> None:
    global _MAIN_MENU_REF
    try:
        root = window._root_widget
        if root is None or not root.exists():
            return
        if main_menu:
            _MAIN_MENU_REF = weakref.ref(window)
        _epw_snow_clear(window)
        if not babase.app.config.get(_CFG_MENU_SNOW, True):
            return

        party_window = hasattr(window, '_W') and hasattr(window, '_H')
        width = max(1.0, float(getattr(
            window, '_width', getattr(window, '_W', 400.0))))
        height = max(1.0, float(getattr(
            window, '_height', getattr(window, '_H', 200.0))))
        count = 64 if party_window else 32
        size_range = (3.0, 4.5) if party_window else (3.5, 5.0)
        opacity_range = (0.28, 0.48) if party_window else (0.55, 0.85)
        speed_range = (1.4, 2.6) if party_window else (1.0, 2.0)
        flakes = []
        window._epw_snowflakes = flakes
        for _ in range(count):
            size = random.uniform(*size_range)
            x = random.uniform(0.0, max(0.0, width - size))
            y = random.uniform(0.0, max(0.0, height - size))
            widget = bui.imagewidget(
                parent=root,
                position=(x, y),
                size=(size, size),
                texture=bui.gettexture('circle'),
                color=(0.88, 0.95, 1.0),
                opacity=random.uniform(*opacity_range),
            )
            flakes.append({
                'widget': widget, 'x': x, 'y': y, 'size': size,
                'speed': random.uniform(*speed_range),
                'drift': random.uniform(0.0, math.tau),
            })
        window_ref = weakref.ref(window)

        def tick() -> None:
            target = window_ref()
            if target is None:
                return
            try:
                if (not target._root_widget.exists()
                        or not babase.app.config.get(_CFG_MENU_SNOW, True)):
                    _epw_snow_clear(target)
                    return
                w = max(1.0, float(getattr(
                    target, '_width', getattr(target, '_W', 400.0))))
                h = max(1.0, float(getattr(
                    target, '_height', getattr(target, '_H', 200.0))))
                for item in target._epw_snowflakes:
                    item['y'] -= item['speed']
                    item['drift'] += 0.08
                    item['x'] += math.sin(item['drift']) * 0.35
                    if item['y'] < -item['size']:
                        item['y'] = h
                        item['x'] = random.uniform(
                            0.0, max(0.0, w - item['size']))
                    if item['x'] < -item['size']:
                        item['x'] = w
                    elif item['x'] > w:
                        item['x'] = -item['size']
                    bui.imagewidget(
                        edit=item['widget'],
                        position=(item['x'], item['y']))
            except Exception:
                _print_exception('Snowfall update failed')
                _epw_snow_clear(target)

        window._epw_snow_timer = bui.AppTimer(0.08, tick, repeat=True)
    except Exception:
        _print_exception('Could not start snowfall')
        _epw_snow_clear(window)


def _epw_menu_snow_update(party: Any = None) -> None:
    menu = _MAIN_MENU_REF() if _MAIN_MENU_REF is not None else None
    if menu is not None:
        _epw_snow_start(menu, main_menu=True)
    if party is None:
        party = _ACTIVE_PARTY_WINDOW
    if party is not None:
        _epw_snow_start(party)


def _restore_stock_menu_logo() -> None:
    """Remove a logo wrapper installed by an older EPW version."""
    try:
        import bascenev1lib.mainmenu as mainmenu_module

        activity_cls = mainmenu_module.MainMenuActivity
        original_get_logo = getattr(
            activity_cls, '_epw_holiday_logo_original', None)
        original_make_logo = getattr(
            activity_cls, '_epw_holiday_logo_original_make_logo', None)
        if original_get_logo is None and original_make_logo is None:
            return

        if original_get_logo is not None:
            activity_cls._get_custom_logo_tex = original_get_logo
        if original_make_logo is not None:
            activity_cls._make_logo = original_make_logo
        for attribute in (
                '_epw_holiday_logo_patch',
                '_epw_holiday_logo_patch_version',
                '_epw_holiday_logo_original',
                '_epw_holiday_logo_original_make_logo'):
            try:
                delattr(activity_cls, attribute)
            except AttributeError:
                pass
        _winter_diagnostic('stock main-menu logo restored')
    except Exception:
        _print_exception('Could not restore stock main-menu logo')


def _fr_install_winter_map_hook(
        activity_cls: Any = None,
        winter_texture_handle: Any = None,
        maps_module: Any = None) -> None:
    try:
        mainmenu_module = sys.modules.get('bascenev1lib.mainmenu')
        if activity_cls is None:
            import bascenev1lib.mainmenu as _mainmenu_activity

            mainmenu_module = _mainmenu_activity
            activity_cls = _mainmenu_activity.MainMenuActivity
        if maps_module is None:
            import bascenev1lib.maps as maps_module
        if getattr(activity_cls, '_epw_winter_map_patch_version', 0) >= 1:
            return

        # Reuse the true native method if an older EPW wrapper is still active.
        original_on_transition_in = getattr(
            activity_cls, '_epw_winter_map_original',
            getattr(activity_cls, '_epw_holiday_map_original',
                    activity_cls.on_transition_in))

        def _epw_on_transition_in(self, *args, **kwargs):
            if not _winter_menu_enabled():
                return original_on_transition_in(self, *args, **kwargs)

            original_the_pad = maps_module.ThePad
            lake_frigid = maps_module.LakeFrigid

            class _WinterMenuPad(original_the_pad):
                """The menu-sized pad with a winter surface and backdrop."""

                @classmethod
                def on_preload(cls):
                    del cls
                    pad_data = dict(original_the_pad.on_preload())
                    try:
                        lake_data = lake_frigid.on_preload()
                        lake_texture = lake_data.get('tex')
                        if lake_texture is None:
                            raise LookupError(
                                'Lake Frigid scene texture is unavailable')
                        pad_data['tex'] = lake_texture
                        _winter_diagnostic(
                            'Lake Frigid platform texture loaded')
                        reflection_texture = lake_data.get('tex_reflections')
                        if reflection_texture is not None:
                            pad_data['_epw_winter_reflections'] = (
                                reflection_texture)
                    except Exception:
                        _print_exception(
                            'Winter platform texture unavailable; '
                            'using the stock The Pad texture')
                    try:
                        handle = winter_texture_handle
                        if handle is None:
                            # Use the handle already loaded by mainmenu; the
                            # Android package root may reject re-importing its
                            # private catalog-asset module here.
                            scene_catalog_assets = getattr(
                                mainmenu_module,
                                '_classiccatalogassets', None)
                            if scene_catalog_assets is None:
                                from bascenev1lib import (
                                    _classiccatalogassets
                                    as scene_catalog_assets)

                            handle = (
                                scene_catalog_assets.textures
                                .lake_frigid_preview)
                        preview_texture = handle.get()
                        if preview_texture is None:
                            raise LookupError(
                                'Lake Frigid preview texture is unavailable')
                        pad_data['bgtex'] = preview_texture
                        _winter_diagnostic(
                            'Lake Frigid menu backdrop loaded')
                    except Exception:
                        _print_exception(
                            'Winter backdrop unavailable; '
                            'using the stock The Pad backdrop')
                    return pad_data

                def __init__(self, main_menu_style=False):
                    super().__init__(main_menu_style=main_menu_style)
                    # The stock ThePad mesh keeps the exact menu footprint.
                    # Reuse Lake Frigid's subtle transparent reflection art
                    # on that mesh instead of importing its map-sized geometry.
                    reflection_texture = self.preloaddata.get(
                        '_epw_winter_reflections')
                    if reflection_texture is not None:
                        try:
                            bs.newnode('terrain', attrs={
                                'mesh': self.preloaddata['mesh'],
                                'lighting': False,
                                'overlay': True,
                                'opacity': 0.12,
                                'color_texture': reflection_texture,
                            })
                            _winter_diagnostic(
                                'frozen lake reflections loaded on native pad')
                        except Exception:
                            _print_exception(
                                'Winter lake reflection overlay unavailable')
                    try:
                        self.background.color = (0.72, 0.82, 1.0)
                    except Exception:
                        _print_exception(
                            'Could not tint the Winter menu backdrop; '
                            'keeping its native color')
                    _winter_diagnostic('winter menu pad created')

            maps_module.ThePad = _WinterMenuPad
            try:
                result = original_on_transition_in(self, *args, **kwargs)
            finally:
                maps_module.ThePad = original_the_pad

            gnode = self.globalsnode
            gnode.tint = (0.96, 0.99, 1.06)
            gnode.ambient_color = (1.0, 1.02, 1.08)
            gnode.vignette_outer = (0.62, 0.70, 0.84)
            gnode.vignette_inner = (0.96, 0.98, 1.0)
            return result

        activity_cls.on_transition_in = _epw_on_transition_in
        activity_cls._epw_winter_map_patch_version = 1
        activity_cls._epw_winter_map_original = original_on_transition_in
        _winter_diagnostic('winter menu scene hook installed')
    except Exception:
        _print_exception('Could not install Winter main-menu map replacement')


def _install_winter_hooks() -> None:
    """Restore settings and patch the winter scene before first menu entry."""
    try:
        _restore_theme_preference()
    except Exception:
        _print_exception('Could not restore the EPW theme preference')
    _winter_diagnostic(
        'main menu Winter scene: '
        f'{"on" if _winter_menu_enabled() else "off"}')
    _restore_stock_menu_logo()
    _fr_install_winter_map_hook()


def _fr_add_mainmenu_button(menu) -> None:
    """Add the Inbox button inside MainMenuWindow's root widget.

    Uses the same coordinate space and layout variables as _refresh() so the
    button survives every _refresh() call and sits in a stable position
    regardless of UIScale.
    """
    global _mainmenu_shortcut, _mainmenu_badge
    try:
        root = menu._root_widget
        if root is None or not root.exists():
            return
        _epw_snow_start(menu, main_menu=True)
        # -------------------------------------------------------------------
        # Reproduce the layout constants from bauiv1lib.mainmenu._refresh()
        # so we can place the button consistently at every UIScale.
        # root container is always 400 × 200 (local units).
        uiscale = bui.app.ui_v1.uiscale
        if uiscale is bui.UIScale.SMALL:
            button_y_offs = -160.0
        elif uiscale is bui.UIScale.MEDIUM:
            button_y_offs = -180.0
        else:
            button_y_offs = -260.0

        # how_to_play_button layout (left-side block):
        #   side_button_width  = 200 * 0.4 = 80
        #   side_button_scale  = 0.95
        #   play_button_width  = 200 * 0.65 = 130
        #   play_button_scale  = 1.7
        #   hspace             = 20
        #   side_button_2_width= 200 * 1.0 = 200
        #   side_button_2_scale= 0.5
        #   hspace2            = 15
        # gather_h = 200 - 130*1.7/2 - 20 - 80*0.95/2 = 200-110.5-20-38 = 31.5
        # how_to_play_h = gather_h - 80*0.95/2 - 15 - 200*0.5 = 31.5-38-15-100 = -121.5
        # how_to_play position x = how_to_play_h = -121.5
        # side_button_2_y_offs = 10
        # how_to_play position y = button_y_offs + 10

        # We place the inbox button just to the RIGHT of how_to_play_button,
        # matching its vertical centre.  This keeps it in the content area and
        # avoids the special-widget toolbar entirely.
        side_button_2_width  = 200.0 * 1.0
        side_button_2_scale  = 0.5
        side_button_2_y_offs = 10.0

        # Rendered width of how_to_play_button in local units
        htp_rendered_w = side_button_2_width * side_button_2_scale  # 100
        # Rendered height of how_to_play_button (×2 as in _refresh)
        htp_rendered_h = side_button_2_width * 0.3 * 2.0 * side_button_2_scale  # 30

        # Left edge of how_to_play in local coords (see _refresh computation)
        htp_left_x = -240.5
        # Bottom edge y
        htp_bottom_y = button_y_offs + side_button_2_y_offs

        btn_size = 70.0
        gap = 6.0
        # Place inbox button to the right of how_to_play, vertically centred
        pos_x = htp_left_x + htp_rendered_w + gap
        pos_y = htp_bottom_y + (htp_rendered_h - btn_size) * 0.5

        btn = bui.buttonwidget(
            parent=root,
            position=(pos_x, pos_y),
            size=(btn_size, btn_size),
            button_type='square',
            texture=bui.gettexture('circleSoft'),
            icon=bui.gettexture('quoteBubble'),
            iconscale=2.0,
            label='',
            color=(0.20, 0.24, 0.30),
            textcolor=(1.0, 1.0, 1.0),
            autoselect=True,
            on_activate_call=_fr_open_inbox,
        )
        cnt = _fr_unread_inbox_count()
        badge = bui.textwidget(
            parent=root,
            position=(pos_x + 28.0, pos_y + 28.0),
            size=(0, 0),
            draw_controller=btn,
            text=str(cnt) if cnt > 0 else '',
            scale=0.62,
            color=(1.0, 0.3, 0.3),
            h_align='center',
            v_align='center',
        )
        menu._betterparty_inbox_button = btn
        menu._betterparty_inbox_badge = badge
        _mainmenu_shortcut = btn
        _mainmenu_badge = badge
    except Exception:
        _print_exception('Could not add BetterParty inbox shortcut')


def _fr_install_mainmenu_button() -> None:
    """Patch MainMenuWindow once; inject Inbox as part of its native build."""
    global _mainmenu_hooked
    if _mainmenu_hooked:
        return
    try:
        import bauiv1lib.mainmenu as _mainmenu
        cls = _mainmenu.MainMenuWindow

        # Class-level guard prevents stacking wrappers on plugin reload.
        if getattr(cls, '_betterparty_inbox_patch', False):
            _mainmenu_hooked = True
            return

        original_refresh = cls._refresh

        def _betterparty_refresh(self, *args, **kwargs):
            result = original_refresh(self, *args, **kwargs)
            # _refresh is the stock MainMenu builder; its root is cleared and
            # rebuilt here. Inject directly into that same root after stock
            # controls are laid out, not into overlay_stack or a separate UI.
            _fr_add_mainmenu_button(self)
            return result

        _betterparty_refresh._betterparty_inbox_patch = True
        cls._refresh = _betterparty_refresh
        cls._betterparty_inbox_patch = True
        _mainmenu_hooked = True
    except Exception:
        _print_exception('Could not patch MainMenuWindow for BetterParty inbox')


_ORIG_PARTY_WINDOW = bui_party.PartyWindow


def _party_window_factory(origin: Sequence[float] = (0, 0)):
    global _ACTIVE_PARTY_WINDOW
    try:
        window = BetterPartyWindow(origin=origin)
        # Keep the controller alive while its widgets are visible. Its button
        # callbacks are weak by design; without this owner reference they can
        # become no-ops immediately after the factory returns.
        _ACTIVE_PARTY_WINDOW = window
        return window
    except Exception:
        _ACTIVE_PARTY_WINDOW = None
        _print_exception('BetterPartyWindow failed; using the stock window')
        return _ORIG_PARTY_WINDOW(origin=origin)


_EPW_OVERRIDE_LOGGED = False


def _install_party_window_override() -> bool:
    """Install our filename-independent PartyWindow factory."""
    global _EPW_OVERRIDE_LOGGED
    try:
        import sys as _sys
        module = _sys.modules.get(__name__)
        if module is not None:
            # Keep the compatibility alias only when it is unused or already
            # points to this module; never steal another plugin's module name.
            existing = _sys.modules.get('Enhanced_PartyWindow')
            if existing is None or existing is module:
                _sys.modules['Enhanced_PartyWindow'] = module
        changed = getattr(bui_party, 'PartyWindow', None) is not _party_window_factory
        bui_party.PartyWindow = _party_window_factory
        if changed or not _EPW_OVERRIDE_LOGGED:
            _LOGGER.info(
                'PartyWindow override installed; module=%s; file=%s',
                __name__, globals().get('__file__', '<unknown>'))
            _EPW_OVERRIDE_LOGGED = True
        return True
    except Exception:
        _print_exception('EPW: PartyWindow override installation failed')
        return False


# Installing here makes the UI replacement happen immediately when the
# plugin module is imported, rather than relying only on __init__ ordering.
_install_party_window_override()
_install_winter_hooks()


def _hot_reload() -> None:
    """Reload this plugin in-place without restarting the game.

    Called from the logic thread (via pushcall) after the updater writes
    a new version of the file.  Re-execs the new source into the current
    module's global namespace so all patched references are refreshed, then
    re-installs the party-window factory and hooks.
    """
    try:
        import sys, inspect, os
        # Resolve from the exported plugin class first; its __module__ is the
        # actual module identity chosen by BombSquad for whatever filename
        # the user installed.  Never assume the module is named
        # 'Enhanced_PartyWindow'.
        module_name = getattr(BetterPartyPlugin, '__module__', None)
        mod = sys.modules.get(module_name) if module_name else None
        path = globals().get('__file__') or inspect.getfile(BetterPartyPlugin)
        if mod is not None:
            path = getattr(mod, '__file__', None) or path
        if not os.path.isfile(path):
            bui.screenmessage('EPW: hot-reload skipped (file not found)',
                              color=(1, 0.7, 0.3))
            return
        with open(path, 'r', encoding='utf-8') as _f:
            new_src = _f.read()
        # Exec into the live module namespace when available; fall back to
        # this module's globals if a loader used a nonstandard module registry.
        target_ns = vars(mod) if mod is not None else globals()
        exec(compile(new_src, path, 'exec'), target_ns)
        # Re-patch the party window factory and hooks
        _install_party_window_override()
        _install_hooks()
        _install_winter_hooks()
        bui.screenmessage(f'EPW updated to {__version__} ✓', color=(0.4, 1.0, 0.6))
        bui.getsound('ding').play()
    except Exception:
        _print_exception('BetterParty: hot-reload failed')
        bui.screenmessage('EPW: hot-reload failed, please restart',
                          color=(1, 0.5, 0.3))


def _update_download_and_reload(_new_path: str = '') -> None:
    """Logic-thread: apply the already-on-disk update via hot-reload."""
    try:
        # The watcher detected that the mod file changed on disk — the new
        # version is already at the same path.  Just hot-reload it.
        _hot_reload()
    except Exception:
        _print_exception('BetterParty: _update_download_and_reload failed')
        bui.screenmessage('EPW: update failed, please restart',
                          color=(1, 0.5, 0.3))


def _fr_post_update_to_inbox(version: str, download_url: str) -> None:
    """Logic-thread: add an update notification to _FR.inbox."""
    try:
        msg = {
            'k': 'update',
            'p': version,
            'text': f'New version {version}, released — download it now',
            'url': download_url,
            'read': False,
        }
        try:
            if isinstance(_FR.inbox, list):
                # Remove any old update messages first
                _FR.inbox[:] = [x for x in _FR.inbox
                                 if not (isinstance(x, dict) and
                                         x.get('k') == 'update')]
                _FR.inbox.insert(0, msg)
        except Exception:
            pass
        _fr_update_mainmenu_badge()
        bui.screenmessage(_T('up_avail', v=version),
                          color=(0.3, 1.0, 0.6))
        bui.getsound('ding').play()
    except Exception:
        _print_exception('BetterParty: _fr_post_update_to_inbox failed')


# ba_meta export babase.Plugin
class BetterPartyPlugin(babase.Plugin):

    def on_app_running(self) -> None:
        _install_party_window_override()
        _fr_install_mainmenu_button()
        _install_winter_hooks()
        _fr_start()
        _fr_install_diag()
        try:
            _fr_check_update()
        except Exception:
            _print_exception('BetterParty: update check failed')

    def on_app_shutdown(self) -> None:
        _fr_stop()

    def __init__(self) -> None:
        super().__init__()
        _migrate_history()
        _install_party_window_override()
        _install_hooks()
        _install_winter_hooks()


# A module hot-reload does not rerun Plugin.on_app_running().
try:
    babase.pushcall(_fr_check_update, from_other_thread=False)
except Exception:
    _print_exception('BetterParty: could not schedule updater after module load')
