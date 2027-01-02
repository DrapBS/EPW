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
# Updated: 3.52 > 3.53 (Fix inbox chat navigation; align profile close; guard holiday logo texture)
# Updated: 3.53 > 3.54 (Use the verified main-menu star asset across hot reloads)
# Updated: 3.54 > 3.55 (Use a scene texture handle for the main-menu logo)
# Updated: 3.55 > 3.56 (Scale the Holiday star to fit the BombSquad mark)
# Updated: 3.56 > 3.57 (Apply Holiday logo scale through the native animation)
# Updated: 3.57 > 3.58 (Fill the Holiday menu scene background)
# Updated: 3.58 > 3.59 (Use the menu-sized map for the Holiday theme)
# Updated: 3.59 > 3.60 (Add Lake Frigid scenery to the fitted menu scene)
# Updated: 3.60 > 3.61 (Upgrade the Holiday map hook during hot reload)
# Updated: 3.61 > 3.62 (Replace the wooden menu platform with a fitted ice map)
# Updated: 3.62 > 3.63 (Use the fitted menu pad with an icy surface texture)
# Updated: 3.63 > 3.64 (Make Holiday logo and menu assets Android-safe)
# Updated: 3.64 > 3.65 (Persist Android theme and install menu hooks early)
# Updated: 3.65 > 3.66 (Enable Holiday main-menu visuals by default)
# Updated: 3.66 > 3.67 (Use main-menu asset handles on Android)
__version__ = 'v3.67'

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


def _holiday_diagnostic(message: str) -> None:
    """Write a focused Holiday compatibility note to logs on every platform."""
    try:
        _ensure_error_file_handler()
        _LOGGER.warning('Holiday: %s', message)
        sys.stdout.write(f'EPW Holiday: {message}\n')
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
_CFG_HOLIDAY_MENU = 'BetterParty_HolidayMenu'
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
    'st_holiday_menu': {'en': 'Holiday main menu: {s}', 'ar': 'القائمة الرئيسية الاحتفالية: {s}', 'es': 'Menú navideño: {s}', 'fr': 'Menu principal festif : {s}'},
    'st_holiday_menu_restart': {'en': 'Restart BombSquad to refresh the menu scene.', 'ar': 'أعد تشغيل BombSquad لتحديث مشهد القائمة.', 'es': 'Reinicia BombSquad para actualizar la escena del menú.', 'fr': 'Redémarrez BombSquad pour actualiser la scène du menu.'},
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
    'Holiday': dict(a=(0.88, 0.12, 0.18), b=(0.10, 0.62, 0.26), mode='wave',
                    tex=('star', 'circleSoft'), dir=-1),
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
    return isinstance(theme, str) and theme in set(THEMES) | {'Custom'}


def _holiday_menu_enabled() -> bool:
    """Return whether the independent Holiday main-menu skin is enabled."""
    return bool(babase.app.config.get(_CFG_HOLIDAY_MENU, True))


def _save_theme_preference(theme: str) -> bool:
    """Atomically save a validated theme preference for the next launch."""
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
        _holiday_diagnostic(
            'could not write the durable theme preference; '
            'the BombSquad app setting remains the fallback')
        return False


def _restore_theme_preference() -> str:
    """Restore the EPW theme before main-menu visual hooks are installed."""
    config = babase.app.config
    config_theme = config.get(_CFG_THEME, 'Aurora')
    if not _valid_theme_preference(config_theme):
        config_theme = 'Aurora'

    theme = config_theme
    source = 'BombSquad app config'
    preference_exists = False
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
        theme = payload['theme']
        source = 'EPW preference file'
    except FileNotFoundError:
        source = 'BombSquad app config (initial preference)'
    except Exception:
        source = 'BombSquad app config (EPW preference fallback)'
        if preference_exists:
            _holiday_diagnostic(
                'invalid saved theme preference; using app config')
        else:
            _holiday_diagnostic(
                'could not read theme preference; using app config')

    if config.get(_CFG_THEME) != theme:
        config[_CFG_THEME] = theme
        try:
            config.commit()
        except Exception:
            _print_exception('Could not sync the restored EPW theme to app config')

    if not preference_exists or 'fallback' in source:
        if _save_theme_preference(theme):
            source += '; EPW preference file seeded'

    _holiday_diagnostic(f'active theme: {theme} (source: {source})')
    return theme


def _get_theme(name: str) -> Dict[str, Any]:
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
    _CFG_THEME, _CFG_HOLIDAY_MENU, _CFG_FX, _CFG_SPEED, _CFG_HUB_TAB,
    _CFG_HUB_SORT, _CFG_AUTO,
    _CFG_MENU_SNOW,
    _CFG_SAVED_MSGS, _CFG_MUTED_PLAYERS, _CFG_TRANS_LANG, _CFG_LANG, _CFG_TEXTURE,
    _CFG_TEXTURE_NAME, _CFG_RECONNECT, _CFG_ALERTS, _CFG_QUICK, _CFG_CMDS,
    _CFG_AUTO_SEND, _CFG_TRANS_SRC_O, _CFG_TRANS_TGT_O, _CFG_TRANS_SRC_Y,
    _CFG_TRANS_TGT_Y, 'BetterParty_AutoGreet', 'PartyWindow_Wave_Colors')
_BACKUP_BOOL_KEYS = {
    _CFG_HOLIDAY_MENU, _CFG_AUTO, _CFG_MENU_SNOW, _CFG_RECONNECT,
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
            if key == _CFG_THEME and value not in set(THEMES) | {'Custom'}:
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
    return settings, normalized_favorites


def _settings_backup_json() -> str:
    cfg = babase.app.config
    settings = {key: cfg[key] for key in _BACKUP_SETTING_KEYS if key in cfg}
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
        self._theme_name = cfg.get(_CFG_THEME, 'Aurora')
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
        self._theme_name = cfg.get(_CFG_THEME, 'Aurora')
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
        self._holiday_decorations: List[bui.Widget] = []
        self._holiday_lights: List[Dict[str, Any]] = []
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
            self._update_holiday_decorations()
            _epw_snow_start(self)
            # Load existing chat history once on open (avoid duplicates from on_chat_message)
            if not babase.app.config.resolve('Chat Muted'):
                self._reload_chat_messages()
        except Exception:
            self._clear_holiday_decorations()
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
            if self._theme_name == 'Holiday' and self._n % 2 == 0:
                self._tick_holiday_lights(el)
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

    def _clear_holiday_decorations(self) -> None:
        for widget in self._holiday_decorations:
            try:
                if widget.exists():
                    widget.delete()
            except Exception:
                _print_exception('Holiday decoration cleanup failed')
        self._holiday_decorations = []
        self._holiday_lights = []

    def _update_holiday_decorations(self) -> None:
        if self._theme_name != 'Holiday':
            self._clear_holiday_decorations()
            return
        if self._holiday_decorations:
            return

        try:
            root = self._root_widget
            if root is None or not root.exists():
                return

            start_x, end_x = 74.0, self._W - 74.0
            for i in range(48):
                t = i / 47.0
                x = start_x + (end_x - start_x) * t
                y = self._H - 12.0 - math.sin(t * math.pi) * 3.0
                leaf = bui.imagewidget(
                    parent=root,
                    position=(x - 6.0, y - 2.0),
                    size=(12.0, 4.0),
                    texture=bui.gettexture('circle'),
                    color=(0.06, 0.38, 0.13),
                    opacity=0.9,
                )
                self._holiday_decorations.append(leaf)

            light_colors = (
                (1.0, 0.18, 0.18), (0.25, 1.0, 0.42),
                (1.0, 0.78, 0.18), (0.25, 0.68, 1.0),
            )
            for i in range(12):
                t = (i + 0.5) / 12.0
                x = start_x + (end_x - start_x) * t
                y = self._H - 12.0 - math.sin(t * math.pi) * 3.0
                color = light_colors[i % len(light_colors)]
                glow = bui.imagewidget(
                    parent=root,
                    position=(x - 7.0, y - 7.0),
                    size=(14.0, 14.0),
                    texture=bui.gettexture('circleSoft'),
                    color=color,
                    opacity=0.24,
                )
                self._holiday_decorations.append(glow)
                bulb = bui.imagewidget(
                    parent=root,
                    position=(x - 3.0, y - 3.0),
                    size=(6.0, 6.0),
                    texture=bui.gettexture('circle'),
                    color=color,
                    opacity=0.9,
                )
                self._holiday_decorations.append(bulb)
                self._holiday_lights.append({
                    'glow': glow, 'bulb': bulb, 'phase': i * 0.9,
                })
        except Exception:
            _print_exception('Could not build Holiday garland')
            self._clear_holiday_decorations()

    def _tick_holiday_lights(self, elapsed: float) -> None:
        try:
            for light in self._holiday_lights:
                pulse = (1.0 + math.sin(elapsed * 4.0 + light['phase'])) / 2.0
                bui.imagewidget(
                    edit=light['glow'], opacity=0.12 + pulse * 0.3)
                bui.imagewidget(
                    edit=light['bulb'], opacity=0.58 + pulse * 0.4)
        except Exception:
            _print_exception('Holiday lights update failed')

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
        holiday = self._theme_name == 'Holiday'
        if 'joined ip' in low or low.startswith(' joined'):
            return (1.0, 0.8, 0.42) if holiday else (0.62, 0.75, 0.9)
        if me and low.startswith(me + ':'):
            return (0.65, 1.0, 0.75)
        if me and me in msg.split(':', 1)[-1].lower():
            return (1.0, 0.86, 0.35)
        if holiday:
            sender = msg.split(':', 1)[0].strip()
            return ((1.0, 0.66, 0.72)
                    if sum(ord(char) for char in sender) % 2
                    else (0.7, 1.0, 0.78))
        return (0.94, 0.96, 1.0)

    def _display_chat_message(self, msg: str, content: Optional[str] = None,
                              index: int = 0) -> str:
        content = msg if content is None else content
        if self._theme_name != 'Holiday':
            return content
        low = msg.lower()
        me = self._my_name.lower()
        if 'joined ip' in low or low.startswith(' joined'):
            icon = '✧'
        elif me and low.startswith(me + ':'):
            icon = '✦'
        elif me and me in msg.split(':', 1)[-1].lower():
            icon = '✧'
        else:
            icon = '✦' if index % 2 == 0 else '✧'
        return f'{icon} {content}'

    def _refresh_chat_theme(self) -> None:
        self._clear_highlight()
        icons = ('✧ ', '✦ ')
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
                _print_exception('Could not restyle holiday chat row')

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
            ['themes', 'holiday_menu', 'custom', 'random', 'auto',
             'texture', 'fx', 'speed'],
            [_T('st_themes', n=self._theme_name),
             _T('st_holiday_menu', s=_T(
                 'on' if _holiday_menu_enabled() else 'off')),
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
        elif choice == 'holiday_menu':
            enabled = not _holiday_menu_enabled()
            cfg[_CFG_HOLIDAY_MENU] = enabled
            cfg.commit()
            _holiday_diagnostic(
                f'main menu Holiday visuals: {"on" if enabled else "off"}')
            bui.screenmessage(
                _T('st_holiday_menu_restart'), color=(0.8, 0.9, 1))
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
        self._update_holiday_decorations()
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
        self._clear_holiday_decorations()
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
    b'lLM+3pN7bDoVXLZDUxhF7OLIOosmcGCbC4lwcOC7bXi84MoDJM5RvuI1VNdNm1ngui1/DYIN2jkD1l2R3l2eFoI7qLJZGRXIY/tBPKmVG0Dml1qpC8092dsVuc6RByQBSQjQq86Q6IIX0EEILb5KESq/AV66joU6tQYQc5tCBqMh3l5UipCUdc0kQnEpbfxy3OYmkM5PSZIl9/4NHDtHe6r/DZ/u5pEiZ8J+n50w93Ts/4Z6LWeEiJcofkZFiRpxaEUCOk2a5gLMZMhrxPuCfRQSW9l7HPMfTItaf8KUtzT2DtHznIxDJORmsfcnoG0Z70MBBLyDXBK8xC9F0MuA7Rmg2GghW8ZpVGZc/ClccFg6u4t/x9UYv02F7oobLn1dt9ZKLae0LITTT62isXsTAfnE2nTrFsgqRvPCmZvaB4SDZdnypnZXcHCfATEa+vxORs8wGOnvxwYWuNjo2k3l7qlBRvYjab+mJMFJFRbM8jjDBfURLmP+68S0C3Dy2jzI+0jJmXJA5V3nWZCvzPJpyOQqOt2++9f/vZ4YkAOct+QAeb8R9NNJy1mpidCZakNMWbaC2GVFRgYJg5aaeNYXZSUeJ0ZY0o0XHj9qlCEyCZNvrlQk5V29711imRtmvdI5R192m3x8fFMRaRUxcll499C8ChRz91AtsL7ceePvsGD82vI+0JXGhcXhPUGON0DeIdc7ugi1y+lcwUQBhrko+kNJ55rFe64j/a6FvIVtoBEQDIz3o9YHbnQfdlEpnwAe1STAxVXW/UH6Cs+obQzEu73lFWlkLRDcKbIzPEUiDFQsj2TXYRnfyXCzoOHnB+bgo6lGIwV1NWO6R6qZOP+1WaLZQAVzCIYcn/8IbwFKKJAAAejWBF6GyiPawjTqyysXu39+yhrKggwyyMi1atEP0eP2sJ0+3fmlciyHuAtGnaiQiGeDi5FCMU2JqcRBaTg8p5Gl3zLHLDa+cCV28snAt7g9mMgt57uZXrNisX0q'
    b'd9DajsS88AimsyFpPdSQuE+NOVVH7o4ZWH8tHUn6xgqFkH+uMmFoRojEK8NRqHuYbND9/b3PzGdhCxe8kb9/dyTQCBtrJh3vxqlAzwo8WVuBG6Q2E8H58fdLz6cQTIEmmPKAZsNobLm/2TKb3SqyAkqR34xCzNEHBjLOB/U6wHWlN2ScWuoTu7iFYEEvIdlF+vVUbxcxdczPzb3xJLUgdR8TR9EKLbHQB2exZWJT3c7LGwtOsMmuuCvhIA42kpp+zkwmb3cTiZ26ukr/ozKKumioJ+ynFtoBywvBcsRD+0UNPLP3Ctr3oL0fCMX1MHbmErA4wgXA/VY2j52AQido9QqUPoQM5ou5oXIZwN7CbMXg7lbG+XrSoP7yHuOgcTo5gWBKxXP9DQutDf0uh6Fky/X9orSlqKDumtgwwDxGKuxuWKU/kQC2XJsJOiIt2REebd6HPnhmWfkAPn9TEbs0UdlEBC/cIUFgKu9ZNM2C03fj/4ASpxBj6LoHAfLCB55GBcOQAWelVZ+3A85gAVvjjH8wiDZrpdViA9jvdmDrzysUyq47T2ebM7qJOgHRF51lUnoS1Dlfuxgcgn9+DVx643CjFH5LdceUIBlJTbn+GSQUWpi2vUvUIs6S2YmKAfYyqLQcSCEf504NZx3llqh3/ESqJRUJoH3VVZzApjxZoiyZeCS8rfhU/V0siO6weSLz1JuJXCurDi24CkZn7ZoK2ivvWjpImda4PFAbLfITCaIQsBrAWNWs9WoO7DuhTiBI1elMYgAS626iUfIHX7Lee+BHzd7WAQIsBXZd6Z2QxFBYwtmi0/+noy8Z2l0AGkPnRyd0sAf7XFiuOB4lrhGR+ecVWHAfpEe913H6wNIW08T8fd272QPbWpgDyJbCAbxMd2Hvzc6KOGuXTQTdryF477K7nkrsyO9FASoCi4DOjl04qqvB2xC003L2S3y0UkUHm2uZWvSFnNHGjnu7DW0P4fWEFR/tJVme/RH9I0No'
    b'uuZGK7l8GIZxvgA5As2WuzEPyH5049jAYX1v+RuqjUdpGes0fkOJQSTaBHwd0t+rFhQkdrkQZ1lf6DFEZApdyhZsZUJV4NOwmDH6eJaYEFeHeCpPZ/gMfR+iyEwvcvAQsOpe01sJgxS5CNmWpX66QjWfZkrBNJYHcWaoHsNiAJgnUqpBdNEQA1/6Mk/WjhqUZE+hTT6HXZ/DjWChrX2WUm4YdksBQ2C3k4N8oYPsbcnWAYM/GpHJfq4b4Gf7ZWyHhQcbznXg6RtR3LI8nKlK3EOQDFgXO4f1RBb6L0ODjrIDPC27B6QtRnwwK979+4chh2CIgDv2PicxbeNLuRzmtRM22I8nDZPJVSJdeF4nd91BKFjxNMy/pcUZm6xWGGgf6VSERixJIdGsL4PuriRjfxBGtlI7ilMjC6jaj970JJJNdzXs2BL1EnQSTeOSVjcq/fq9rhir98fstFgb3Ki8cOmWC36h+U1luWiumZTxu8awHbguIW3A8g0Z6JDNFGeDowaCEap4GZp8g6J8Por8QlApwtmj5bJN9/EbOgU2jvaJGc2sqre06PbAxYq0efPZmzRdT9qKeuzYdVAfL3vhPpzitf7wIVj/xcNoxpcEvQW9DvSMq9HMdCog65tADMgbXBWi5l2RrO+j3lE+2yrw/SipQoUG0SGxdrgDTjwmglf4+xV4+8+wOe70Hy4HWCQPHbSuzl/MgIJVFwD+jBNXWsaGJfnIK9A0LcBBJ3EuHx810hQ/rfcaLwBGmzjkaCnR+utscwGrl9Rkrmo6bmzpipa4PcdKhfCPpnMXq3Zh2KdN/AfQk5dTX+6q+xOSc3R2M5FC4HQKf+JnRSWmmeC7EBb/0aUTCAdH9DlrFsXZzGG8Y2zmARcBcCZYwI4TIHxOWfUkQlAk6j5XOKtr0sge103CKZb4y6/x7HVwZIcMIws2PWO9hWY3QJ66rqxrPqNw/pp4U2P28sfnL0DwFgl2gFTMkic+xVxZPiXCople'
    b'sKGRBNEcegVLTE/qoVhP+5tG+rw+rgjfV8aOBpSePnZgOOFy9MesVelRFiZa7+Amjq2M14JsV39jAfhrJ1i8K98BvJWpjIUMbwwhfPAKiN2ltyxfHHVKGb4In8ug4MxvV+H5/Ha117ahqejmg/ufIYRPKq5BhNg8dFFGsFugLmhATs0MgvSAoLmSK/RH5D3P+ijW+9o3k1MwayRnC1Q1eAw85uwAYDwgT4Nd3K6A6jViniqtD/NmY89+4hVIIuhj146g+ElbEB9UBygbIBSWchjTS0Mx9yK5huBKejks8yCeujmfNVDYgZqIOWlS+oXiGZ993x8mY1Q0QdTTSlFD3ZcsYpjbpCXnrVVyUAjwBoeNfJ3WKCAwuCmG4tIbKuFy4JpsZo3qiLN8B/ws6yKR0AI1efShLTPL/dHDYjOAiMWNiBvzmcesYfb12TEh5oQxsrfaFM/fhU8VoLlPNBsAzNcROyF5QTAPzTxcvsKx09bx0HTOesTH7vOLtwJQiiQD51Z4v8rsGdzUGFolM5WoqxRtfgJtxRfqvuxEgfpgY3eNEpJA6kXL3j++dB6Gv0Rf1XNc4zqNUZ7AV/P5UQYcXnPyjsAa+CtlOY75eCRKy0cA1H/f8hQaK3xTIKIlkcmd+WSLCuVRE8Yn+YShf8+616xP3RUwsZa60CW1MQ+Bn8IPyJQzbTxWv50Dk3kfg+h7wAbdXQARGNO2jK94Xrjx6dkjdEQx9holCgy17f/G3zvDStHfMgMEzprAA+CLh1DbZ9hhEdpbMG3nKiG4Qz/AN8vrYQExUbMhxEgdI5AlXrD7KVIju7KA8YN+HW+be7o+sbAE5yNll9Wom7tzGCy3qDLqiAmps8KXtvwrOTTDlyUujp2Ha9Ct3x1iNtPAnqCc1HLw2CSsGMI0NBn3MMhghB4+ljR45cRL9DR+3kNcdjhPrtigMDR8SQi+dEfoX2LrkEJjY1paZVp29Jp6monlJnwKm6YVU59zrKM30y6c'
    b'jk3PsM2MXKBBHmdCkKBia7VOMGN9qJm5znIe9uohGk2EVNyEaMCRpcvTV0+jCKIuyhIdtNIBvnCcIbMAFuFH1wg0U0Rrhb2SF8mFnFbP+wZpfTpBeW4mXaDfP9Fj0XNE8eQu4+G1VgyUvqIbU40IOsZBIsM+QObmd/S2Q5AVfqIjXQd5+zCK4mQB4KVemFb92iV7Kdk6eu1Y3ZwKczLpByva9o28CkBSnqyfjClp+DeGGhoPk/rtA32zClqQuQgMjSt/BucDGlOh+hZ+CqG1DkDL/8YlorJgQpW9MF/lJp1Yitp3G9DLcuIlyc4iLM4/1j/4bxqna8RRjLJdNijku8lmLH9gnqk9r03yqah5YvBLgYP9RuHJkEw0Ub2mYpAD4TlZ9STURkGqAcaxerTpPPG2QBzRhTUOMqY0xaKLGFDBdbQ1F6cpM5yxUbsZMnPNBGPLwNxtEkiFIzoskwfEVZjg6d649VDcsEmr58ZRqYiQNSerktJjQ25+H2ARrXFADpzB/COQm8S3XAxwqiGumdH+z8h5MpkXHVP18SE0lUhwfDZYpGVxW0ylHmhmiZLuO56VVYlUFucNVCkQv/hxc1ipNnfeVo+z+XdNnkJ455TEJzpd3OAtWK2Qm+6mTsndymkIIgV9aRqzAkJ3aVAAyM0J76t6gPNMPbaXxvPH7U8f3rZvLc1tOcGsyf/hiTS3VjlviLlBBiAVSvSe1ctxn6RP97FRPam1TN3Uwl9yaNResFy0TS6snWBdJXzaAYLEFpPBIsyRsOTDfIHI5pxl5vlt2otzKfBvBsdCLznf8NDqzs4n+oNy0salzKugLuhH5ESrOh705SGhMSRfiQvNyR+fB7aifDuBAYGsBQhIZC9/50jDsuSrHqa0KtX/rMnkeuB8exlSHQ3TSpdPo9gj7Xgc8/mMdzjk2aI3+pv9s9STMwYJdqNfJRvxNLO5jHM8h+rxkbev3r+cliQHYAQAQFpvrvpEAI/8wuGBry8+'
    b'Q4g9Dot/dUf+vrDhq8wHDwjn7RCcZcdIdKvh9Fan60pRhltINssHfaAplAz/8ZLrCxZ/1ZE0rlaqVKRTyHNnOwq9wv+rxTYfimEm6Z2xoXJv9wCPPss3AHQWIUBf23IIj6bRzcbWZvF3RCo7QFnUeW+cQULB6gnRcpYdTK/0pq40hVxbWLiowhzbG0UE8pESsnwjCz1LssMs63WBCTPKx9y9dVC3XrQvEw7gDia2UoYvB8G8rmYvaF9ZcY/zhRJ/IT7qbivqu8Adl19gOYy9N+Q1htBqoJlcc/+r8V7HUlxDxdGvUYfBbOM4FlLuAO4RL8EPxUtNJktxrbx6jdB2DS8OAa8amplCnV4mv7CatsuSWVUgsZ5DHl+U9mrYNE7XSmWCV1LjezN7T4EcgTb/WUBnjwoUq7XwqKgL2IzRunNrGDAenCaTfaRh+Myfvb5eecjwz7+MJJ+5VUdyHbgHXni/H0L1S5c3gsnjDG6mWBFw4ru/2JgP1WI7qTQITsfWfm86SSyrzDXt+Guy3EfVnzwgrRycuobmMu8RrA6btFKThF2TOBGkU31ITzrAi6C+3G2DvpCSEteqdVmdJarit91Z+3FLOyUY3BTIjZXlSYOuu05KZW3H7/kLlzC1cGj1yOeY19tBv+VkZhrBd1XAYtWYb10RPZRs78ELhwadPuhbJOUpWthpIaG1V14n61li3YSScmfFZWVS88xcSHM5jquDbkZ1t9TviFRhhwR0NP25pzEsgUaq7eMRBaIzGFpIPi3lvuETKAMJigFnpgazuJ0Xi6PD7IF0X/GFv+b0N4idSz1dmqB1LmHN+XclSjMkq2yG9EMgCKyojEqZp+qmJZW80hW4gVYdNu0IZzb2DnCrj5sW1zTh/TD6GLJSxyYCkGxZ+s1eagatDmkywA6wmOguqBtLoagtEMWJVSzmP/IgtWoC7cGKswvgYX5vUr1KEZmFPWF9J8669QXkD12eG5DdkI/0gIfrPOdYPV3w'
    b'n8+Jbm1+SOXoiNc2MSjRq14ntzxFw9tHzkpHhsqAujP2DcfnzeOb23agdZA62+N3aTJ7ILQ4lu0GnPRco75W67jnrY9prT3+PAlvqAutFLxV+yWgLnlJDnQyl3gD88urY1eYdHqarONxDCopYAChVEQVCwbX2pGCjLPOkB4CRbb++FRExRerE+zLZkx9ZDfJviNIOn7rL6kIwosafv23tluSbaP0mQ6ylFqp+uT7+LRGgKm58Lhif6M5jKE/um7SUYrZXDNYkzO2+KLGubk7cWFz08+IvNnxbLmW09STfOsdUz4ZCHOQVNluHLEPOoTjeAkU5fY06Ic87VxWFQ6Vdmvhnag+Rn6uS7CsgtCfwjibpzCN0ZthBwNvIY/C+sDhql+348tNiDzTN4W02V2YiQSSvUAzogELcMwSLs/Mr56C7GwkutbUcAnYt3Jhc0ymvtvVigU5Y4EP59fWxKO9toRjw1uWo80ErZRI3jQbOiB6Q900n0ch4X1w63gqG61xacDGW6CUxaF/O3WSOsV24/QU+jBlg0fhTMHQu3jcrQ9LfDwO5I8uK+QhnJOQkbISrWcvT59xh9VHr6qppnPHqRU8SK36tQH5JsxrPd0EfHVRLhtKNDN5yX3B/VhTASmxWsKI0oVXJT1Y4K+rRgiSVinVVLKJeQYMKABRsEZ9mwe5X2kQZgmTYfLjtLmXdo8xH0rGzMC8LyECa5cFq/72mffiPaOcyABi9WTvzgVdzb5AHxLcELbCvd6bA07kjoSjYudY/GMgq0nRH5OnEvJhQ6g6s0rQu3PIRUHZ2nmEZ3Xjtah76rp3XRWd6Ah/13BylKIzlbgGlFGi+VaYvDV+wU6D62h4tijJVUMAKO0nWiaYAlIdjduKp1tnBYcz99qptbdqCAJwzhFDYf9cS/kI59AIknIvVeKkdoKRZSreGN6SUU855HsDFsvB0TMStjg7Cwxi+wSB5BZPQZ7v6vv9CIA94ApP+TAW64iOZUvS'
    b'KzoSfLY5DY1pa9VXlwR8dqsxWeXWTTeHKBWw2/g1XQIPfknAoyYU+CjK8d6o5Z+fAs4EscNq6eV7nUC2PzNCsdpK77/YJu+fLQpM8nFy+xfjJrsgnop3ApG0ADGQwdsC4Inzp4JyXsxuhM+2Os+UAKXgE+euj+JYuBtbhGeUBDgwjTDyJOXIiFsbo6MdFbALp0ayZh8BLioaZcm7fGTgCZOIabK/dU3GNNJv0tpoT3O5awOnRauOpP1glC+g8yY+JCGfi5POAXg/zvow6zE5A877WrJJDQpLhiX3Mvcb2Y1tOYZzukNV8upQfyF1XR4vqZHVlTX60pu368VLFFbI4AuTxOgcJkbvjyXyNHxdDmPJF2TR87Ks04AdI0RmBuP3heSyI9tIAXLx1GjObJ72HAyj/K0JsOxJgFUlSayBlD1WFtNh3AJRCglpvJyX4gOObg3XLD9BftqojWD/JPar2ftFXFOeVZoiplmUCgK9Kr4zgk4L9LW9WDnhYo1wIh3BUHE8cv4xQr900QPwZA+cUuCCcnOR01S+REssbTo1rntgx4C442eOSQBWB/g3fYn/0H0XjibsVm9cHbJ1rDrYSp1kHpLIk/JB/8SwyGS9PU83ps19Mnyhz+dQoUCDyLpC/IvASasRv8x15EaAdD2Nvgn08FIac7mXsmtjSb5VZajjmhPIpT1VvkpNUGKv/UZ0/GUh8XOqCnsiy3U94osN5p46jcACCme5lj2o2qeYt6d1oiZhPad3KQlG8+yRspwQvS17D9AmqsDIXCf6bpqnnnBcPm7ET/sEikqMuuVaH+AXky+j9IYyW3Ydr405PiDj967MYiKGL9YRpSRFYMMGzN2ZLq5Jwf6OSZfx1EVFbKmfCCqnzjpujyYrd5WGiHdFbMA+6KVIXE9/XU9+i2mNorgdyNGankne+zuF/DVf7o4Hs4DAPxOcGGbLguioVuF80Bdb5TlDUvbhE2ZTht6Oem5a5TJDYATz9UZfweLd'
    b'zGEnsq5CRKoBrbyF+CT7572eMpt5Fuy9LWc5cbtVjAftCqAuer9CCC56U6Vb2Jn74fZ06e0S1MRVVMZ9U2oK82XTpKgos4LNfl69mviD2M+WKhOAQCyMAMxpmj9OMdLj9rOalrnrYN696J0p3FSwGINo9r68/pQUmgQJ0E7M8V9ROiL1E/8j8SSaURZ4MUgZ/2SzrKNy6JMoGGu9e95vOZDjmgXXey/vJxOrBuVRU6vN0lMH+2Trch98woUwsK31YsIC3wQmxJtqbSBj6xoQ+JrDRh9xZVq+msT6ZcVROg3cncqa3BF2y5SxHbowexAJvXij+6MSzh0V2j3PkkCdumgZKqOP/jHb6/Rb6ELwOSsVLADmkG4ZAQ5kdcmg58V3ogMHgKSv0fHDJHe2DYIEi/IXUtY0gh/b0d7swR/NDGUT4Fnc/e1+HumtjtuLhRhORJ7Tcgh02MS4Ss953xE/a4s/aVi7ElqKxc7AlGV5/9xqDz2Ryl/Gz7F520gDrBKhxMouIWPR2HnMIV/uVgFhqLu80ZTDgAYCT3PBPblMBwWYhaRy/47hTNkDwFzZhAA8qXonUwwOqflbqi1itmxxQl96jpPlc8hcb+rDKoCIAlgv2190mLjMS1bKenYjdoFE3Vda+T3sL0XMQwsLtSLF91wYTK1YQCrnN1Ri7QMzJfScJseB6dVjHdm8hj/IYMV0D6V7ciJNMuX+LGWnFYo/KkbWsmzKle8PQPgrkuHglPyPmaYrWNIwaJKOhS+skC3ZNP8qx3OihMkaKI3gcbvuphlXme521U9/XlDGx62JDEIKGhES/s1N3l/qi0UPUfC6UechqRHaEf3C9wRDfWywBddXgn9rkq1S8l2yDxPg20L5xyhyY+Z5ATHFXQ1GGY08bpGpTnMfZ1ztmMSoniBCdhJX+Cutiz7iSQiM6bwspKEdLykHvVHAmpHkYQxGlX1SDSVfmgIp4l+Y8k1Iv3ZEP2+LSao4c20hbi0BzK1T'
    b'mE7wq0ap7DMiQVoYsKs67nw17r9OmqvQkUW2dAaEIrNr7YjuV1KgeLjwixNypc86D+Agbn6XkRsxIjTe+bpPDE/7B9yt9wxiMmooS900p099clSmJIAqqu3S1ixtzvUw/YNKqG2lDw3g0JtSXsjNOFQSTYo5WhnvvG+0PM/ae/2d/8gU3yJHygtSgEeiqK52j9b7U72FSs3vPRq6vPve0swJ+vRjlB54jSFxXFoxlmB0ewLUbfpN2nK+z8fzS2gx9VZVw6wGmmzu8NTPjfTlUxaSUYvmo5Jq3vzucNVtjtP1Wez21/EjAOR+KXmDpxWdLqkaEWem8XDmUXGbQwnPUcyBNTgB3W1KWSd93HZUKst0gZnrD8+cA2Pa0sYrcX9t6T5ZbRYtulH00dfbACQCca/59GLzuR1U17zZKJ2Hj7LZ1YCGcTguMQ3Cuhmr69/0Ooclp3wOC9tCByJkFN9KB1mEJCE28Pp+G3bI2uoiVyEVfcTvwpZpeuq1O1ZrKOry9w4USlEgirKzKu4MSUXpbeHY75LMC1aw2pgE+ZLvl0Naea7GXt3PU/2QRtHtxhW7+RWW1XVgcv11B0QwpXcpBZEmMuXQqSfFe3Zv2/HCEW/txTmN4BrLqQ5VXdk/DeVpCEWS+FpVhA1pHiT0+VosGKisGGyAZFAr8XUDn2zJOyIYqpJ63/jUU353tU56LDd+LmQegWbPVlIQ3CvCsfVgTWs5KkVupYLYR+dGk2YtNPSp48xJHyGFx+pIy8QTHZFD9ndd1sydf5pR+Qf8T94CJA31Ax1McKJn+PBUn1G1tqqSZT7ia+SaX8aDrx0+Kb+yagnUcoZdiGiX3jmOA5Dgs0iUJpS4faE85kE1r0dZVOc9wYSN1ipbTsH8GukHq3soswq6baNeIBUUuCYzAtmzzsIBmPxfyQ9l7JtrBQrhQ+/uHdaeFk7tj98ewZv32ZA7yD7qktGmWP8mTDq75CACkpxiKsVmV+LQGswlNWyt'
    b'dC29pD1PasBoJWuwOuVUhV+9mopr2GTaQvywgLbYJ4bBjHSY40sc/qdRQLtVKzP30p6VUGrs6OIwzl5jiNdYsaI8JctFk2WlKm9LvbRTEg4Ywt7Dinw0fFGseSit38NwSgJjS259WYR+jlbqzzjGZC8rXc+6BGlq23SaFo7w27UKojvRhB3ciY3kRrmyjhCJ8pNwQwQtUb80T+Fd2HJySLr3SJwcetNLlUb9mPv0XHS4OEKnYFhfwknnAhT8CmDzYcpZmSmDoKG2YgjNNWULXrauM31rckyMhs+iUbXq+r7dWWTR4fqNv438NqRyvVa+JqoA7dbEJIfZx8lBkv2/BGD1kmqkJOai00mAnB1R7R2oezgurPWlXk5iRkpT2l3HIaqkl1TfxjykRVHyfOwkPfb3yBPHQrfzwXGvqKQq183No69AsJqiZyz0HOBeHndJSKn6laT/3FDiJ4EjBitVROGFUFL99IYRfTo1PBmHxSGQ9uLbPOctLJ3vz8tdMysT+d2ZXCMd2HxLou6IOrecFX5BFvDBfcqk0ZoNqfG4/IJOoc7wWb6sM3CDpxNtzV6YkXgAALKqh2EvDd8VLkszl7cK2no3h+wOpbHBD4ExvLNMJCqYLLgIFkTEKBdWKbNZYcoWnFuU5ukTPp7nto2Bhv2gpzWrHFWjMUhkboD2hL0s8DUO2uD9VwKFMtH7NoFbTRoQRR9vbtM1Vkg4gb0FSKv47MaWX6b1hPIaMjX8nZ2SzTdXgUAK8zWeYfOeYBhkDTZMNGWT4Egyg8RR3kvuHR6q3Lzfpi56UBrc/cU/uqQoqku9Hg+rMAl5c9SQFw9lrbswlYrGeGIwkwIpVxnFOKKrdop7kS+g4p5/cGBKRcIRROHfWYbwllPDF9zNHJkQk6Xzt10O5OUE+mP4ubTvmlajIAGsTIm5N4chf3BEXsDa2HLOsW9fO4IEzNZnAxPWLL5pG4BBeBJRlUlAkmXJolbzd13E66ETGNzwzFeE'
    b'b7EZc3Wn8OupfoWu4qPVjJMsFJb7LxqXozWxdm7Jlm8hvQYCHZ5MMjJlEat85OjSthD8tap3+5P4d8W8n2+HwXV8kvsNqUyuoQ1hC8uLkoZnVN9NtEwbcCFw6G1GJREqMIs72mCPq8vzkzkEtz9OtqJO020yQoLDuL7ZSJhzck7G3HM34jqkgtUQk9GFi/WnX5UJIS9uuOtxrk1lHZz1LcmKrK5WoKY7q/77GXUuAUT73CFkWxswxAQ7ZTe3+YDX2LT+WH7JK6dpu18gSqHeyQ3NGkbTdUsZeM892rvOANBwpMzZGimq2ZWo9OE0g9k/KWRYxUxKehJsjjatWpmy7QwhAuAqq5HZKA6VUEg9qVW4qEkC2NwDnntsJGBuIvVbeBEbH631MISyW7pJj+RiL71QosXJ2S2ywYH6yrxB7PlkN+zNOE/ejylxsMJu5EY70wxP1yZEYVTKtFQI0mmynWNeiDU8SeduzoFjDDRZCpSlLJFzdyzZ18ub5YSLNg4rOtTWNtEfbcGoNaAh77nsLGIEnpb5HlZBAHuZGUXYqMIneuMAAVTKBLQ+KJ5PgUFeyGl88zJrGqXeKbvH5S3rKzGhfJ3J7VjfozAj8Xamzcq+Q3w+vUDK5hLQ9OkqNw3/eOEAGPllVtcxxGQu/7L6UHPNv8GIYXInEM9OFPpQg2atz4BUJW1A+IJM/nLljx9X4PpalDKI20MlIrvsqy0DnLZ0jdrVNxPW3KAVUDfVSkLf8FYFEh7xREj8QpNjsEQ8/xje3NyEfyJ6bjZIzN56Wf88qxNfkv1T24kcL4tl8NpP3Oe2j52xHYr/gk6UmqWPR3xIbm1Kpe25WjnDQ010pGgiBiNwQfaPg4yJR+d9XU7BSyRZiIh9tAcYikSI9Tr0HmfoynqyHltgVgXOw/V2X/OfUeScB4d0727ncmmMFqcoMLUXkSegC2nVZe5xOcvWdO/ZplDIEGelajHbv3hmRYL65ZK/f5hOgaZBFYdY'
    b'moNwYgKr+d95sgEIgBUitp4CrkmLTJFcbLjSVanJJwB89KRvjLJc08zTTBOf+W7BFsmmLMSReeAkGU6ZL1Lsst/cXemUszNbQAhAB0UTSDcK6SsRqIPegOfa2IG8eC7/QkyAALW44b+dJrV39oaQ3J2WqXTFzAwetlH+atRiI3nsqeS7eBgBQ7HtaHrJrhizzTVkWanc6fXGBT8M556/fwB18c7DpptBguw5RaxCaD3BSbYSEJG9GLfR+UW8UIrE5or1T7Php27tZPqqpfkJLdfy8HUOWLxXW101HPmTcu+rc/SXKyt1dRnlAExY7hM0SzqQBEjhBeUeWuZtmNf/caqoZStX/ldsvMd9+WDSMdC6E60HNaf7CFPm9uaAoYyvZbVc9GMYJK7KFT+RKykYFesmnYF+KIq6gR9oUKaHKHAz8rM59RGQP4uUguWi97bDYXswh0MAy1pR0pkjCRr4tjofiQhdX9dh7MbEO0vaDJ4bsLBYHB9IqG5jy8WuBEl3VCrklKdI1NghGLkJ8K+2vw5PeYzU34w2TRUBYRBHCGLDCC63JLsOVt6g8NcWNwAfSdEqj8JorNGDkq8Nbd1YIYGsIq5oQfDXG9NNMNRt183gNGcrr/ECIuo5vZuqsNAjZ6aJriYCA7RqpmltcH+xPocPi8cI4FxxTW6AIBnY0VT+I8USHxH4hCKx2pKSZdmkAGv/U7FSQ+yL3Zu62iKxZjP8ZSmrtKgd6JTdZTiE+ZG7bJef06G5XTynfpTG3NgFZAQs5Iyf7hP5IzNujFM6M4zVdTkvZcIvfee94b20rd5N3NidY3ZXpUv/qxhEiwnxsr2D+ck3ojOAG1i5/pNAqBSW5HlMTqpGcawJ2sbV6WnAqvy9syc7wOuiV5XgnT/yjWVImPsDKwnLbrv/ETaip3OZHhx/SU7rXSfG4S3widNAvjSGZrDaBwy8CkozojMe55WKQhnzapJ85rQyNJB+FkAsje7s+pH3atiD8Eq8'
    b'8z5/vwdwVhXQHMgGHa+7eM4GWXT0c39LZY8G8O7MebrsYLcUGhY/jqymaKlc7+aJn4P9rNXa4/jH6yZamxs71vffYOVWEFIm3Wsk1dQmjt379Nrq/bf/QK9X79UNboStewMrOK+K0x/+LdS3W7hOUb5IZaWJNnwSxGmULYAO4XNoJLVVd3yV7msgqA/NuozALQu0Ayk61Kv5kC8Re8Gt5usJfZs8edCwDPw+6Bs83wbpX+JfUZFnugYUqtLu2VtG812PAuWsDWW2VdkKrDbaQRU/qxU0y5+Xj+0TGVCoc9WJHWDs+2UC/e/cGK0gSGK3w4sS0t1aSopkItayjhgciv0ktR1bhFnGvJvACbsQquVTvseyvITGu1PptOuluJqymF2vKQobo18p2ITDZvHFOzmC3xtqw+ijipUxFH1tqbEfK4HXTzEFxyVWRSEh8RUXKQ/2cjl+pusyNLyCUsTv1TfpWAYPliMs2+RSwpFNYqf+D9vyUq1QJp/icu4bvcOKcr5gZBzLnNlwVu1YvrbCLlm3hSUmkdANnlkBlmjq8XIspp0VzK5aGdfjYo2IHlsC7bfR9ifmWPA/hRo5iBcvFMWoyOeaPwbCuUwGElARH/W1AQ510lTYB2yXbgb7W6Y9o4GRTCLhPgcpeVuzkG56B4PfmS4DYhYtKIt2TIGWJWEPh6Xviep9PmBTc7CyB2JLrDBfr3ocFqqUoy1461bSGpCBxXwDOhIRlK90+XaRApfkOBvCdxG5rK9aUI+V1WFChwlDN0vSw39KFFOcs0fbm91v3AgLY4Y3nq2yYjt+VLRO3ZiS2yeLSjwtXdpIrTqX698iZsSa48AFQLcpwBnxi8fstBmDr0WDnhGroJ4YIcPA17NicvlLQ1xHyWqTo35Ob62r9Ia3lXbha7tQh3blJ6Y5QGvOTd2tDPE2mbjbQoarQrlWpmwfKIKIsPjB7o3MNfhOT5el2BPzM6dWqvELbXM8hOV9AbxJ1aT8LJHT'
    b'x6lyg9nHBBJIUMpdij9x5whw6nLFa1Q7yQ0gLyGNTjAAgU0nlEpmZqpLJvT8qllHI+nGXMi7m+g/Y1Jjpnqhq3QP6DgO/SqSXABIUXS7ubHuRbgBZ9HTgV0uNJko/eISfp6+D73KnVSoxo9FvLi3tTzzDDU7oxl9YThicWpN9Lq3hbjkRsKWgDBye4wb9aR6xWWiWL6lFvrucs3juam5GfH8MYxNTTi0fJumYmDL0hzrfn3ZLiN5VL87fdv5rDiC77MFytcW1sk7hYyewU0ZO8Qo0L3gizx7SRk5Bc9nCriSOmM83mr4O44fCj6u8CbEigJYn3VRNlSMKZYA8uifKoMs+FpEOwkaIKaEwyIHaz3u3x65IqR0NGsGx1S1vPpCNwXVLkGFAn7hIh4W/V0KB2axKJlWGDFh7nnURmz/LlIV19UX66nGWrT9YaOb8fnbNXXDxQpHz1ESUgEnOV4gcUMLGqI5+aQ6Oz04kiYga35Xca0iOttkFB8pgIUHvNju9swk0ILdQa7D4a34SWVLUbhMc83EJupmqRYwK0aeY489ZkZ5PShGybdGneexjHzEAN58KAxXSBYTcLLNKIcOwnUT7u/AFR2bVuqDwhphI6We4/0Se3HU3kABLpWE7Qc3OjD9JMjq76mhaijelYpia4DDeDydLMTLQCsnIcdyVwVPOscpNto8p6SLN5vpCB/n7xf7t40KHP+9k9n0IJYHK8F5VtSpF3jz9iUbw8BmjDzG3GPF8PB0nd/rURnB+WJqedEI6QKdiHh4VATd5iQ3jfwJrVdSqAd2JMj3X9oKkQaKPpCHhc2cIGkaBbgsmZScODtz3MP7psGN/8oU1heEp8TSOY+OJ+r2J+kGzuUPwW31DAAzlBzyAMfhlarRKpXNASMpb1ZpVUwM/J5qnoCAnaDkrYnZ+YZVXr9gd20HbcTnuZMjdtftrKSz/ErweXSdndKF+CBcOu0PJo2YQl8hsWenGKI/jVOMbuvgVa6W'
    b'urVBZvuIyaoAUlhbtB4Nh2aCTapSCLc2fEjixsAOBoh0qMglGcHLzqYXwOzPHV8jsVvbwgjUSey5jb6RI6YerukUr177ezldRz2DicMBgOtoduaY5mDP2hMPE45Ao3+i6NJAzsMXgs+BVhC6hARurumZHCeUbSgBZ8SRURN/YuvhsGJQpUtfhEti5v6ven24s3wcguyCHu1aCDW5H2SYhFhB0cat2gYP1SuIRTM59raXx1VMlguzfvgKnNZyUZNZ62uX1YRlv74wdSrifF6nX4rtin4KMB4DGtKzZiNBkc1UNak3jA86b0lfGn9w7QtPyn1fb3CgnTdjCcwWezALXTobqE8SJnxU6RhZvfwE4FvCAdXeh+5wdkmMHygsTimh18xocAQG5a5PZuDkl+rHwBr6g/tte2LCaLW+UzSTh7NbWeyhFYsJG1DVy/pqLrqwKE/fnqoxdRZTx9IsnxCCeoiwuLw3P76lyY45V2oml4wrz3A5TmfGZ3gPeIIL33/yYwBchdSy9xq46OOfdbG/TYsv4x8XfNSZtO2y6DuWshs9AffZpN7rBiZHupKJLJELvjCTeqgg03uOZNwgRWWDGv5zxmBVbJWHqfb9A4VzqZnF/WOaMVyksxI7vHzzaRh55u5gPy8tIO3izVRUvsuYqwZ82VY1WRIWANMI8H+m+wINVfTMrWKqabcbfmBM/vW+Gt9l+SaJ1KORa0AqEV6HmjXgy2Us9uzCxXJH3LPqLkWBYe3XSlN5up2PO0HiCeycHr1q57rjAsm3IXfcs26bYYPQRq55tlbhYmjGUTF8Yfcb6R/D4vYNYz1NtlAfra26DQlPMRSQ/wLTff//S8Cl44X8hZ/Y1nr/aQog/SoDCr2Rp+Wy1s3b/l3eyasHKwso9uB2ueQp5ekiMF4Orjl+T5quORhquraXKQmLmEi2im+KsfvKkv/LyDqlcwJ8Yq963sffst2Br4f+T3fJOlJl61PEbFAPpBjb5Jmrm1MM'
    b'9BWAsfkPNgbJdUamN3DugeMG6DlhVCqO5qJSuXEDs40Q99aNPt9IGK3O8Tz4vionfaSTGIkzPFNmVAcfH+0C5n35eHwF7m/FXNWvVAd5FYHmeEXoh0yYzDOn0OwHHNppTsyMLa65RgzAQfTVnURwJ7IR8xzCiLbSA74p1DrUp0Rn0FZj50ldzkdJYJTtk1JFSNVtqL4G38AhIRvRBCm4btbcTnaRJIUviIP5UZURNabNBh01B1OrM28rTbKuB7bcm+vXDj9AONsmbSeRm5+RHacPN/6tdmRdeFDf6PdsZjyZzANB+Tp6vpJfuXgIxOgZWRgpGH8K6cAiS0cLoMpUv9rKX6hzDm9qXi21eqT44emM5RReC2t+7OHNYSXjiHfDGwn/Zz/N1ZiR10i8MEuXht+LFmIWu/C8KB++kJmVTmxCj2lCruPo/yh3g/uZXlvxf0HYhCpdQrnrn5oS4d6hUirPWmAANThPEP000sfI1di/SBivZmTsTQEHr6y2Wwe8zH4hqNSTHiTAXvH44irutnHTd9CcjYhydKF7RJImHntafhQA0sLbRCQkFVwkfJzrnIVkHKYsgIc6jMhQ0Js2M6nRLLkYdk5gt1nRqkQpkLT+Bao6ObqYAwYAOZxMK3OgvTJyZXPFvTvYW+1iuy2qAlJhD1QN/tQTQfI20s54VCPJEVhFuhmePw/Ct66eEtlaPEyuK8P0So4+OgsBhA1aUICc3dNzV89ErSYjL8t0RrbOBe9HOHs05gAkf8F3tkCAMA8yothcR0I7rU5tchKtNQltMrHaDcT8IT5G3gEGV7Ocd6rW41NaISf2/3a3TmifYGWICG3FlkEuYvZlQPrnX3N3xlcN72u6G+JGm9/cHm58zNAXuiG5genXVn98RfwF6mUPzc7FGW7zEvf+dTuX4Sn0m+l2ixF3CTxLmOK7u52Z7bVgzwTa3CvRT6tvBB0yJrGB3JDoYtwS5oTKf/N7IKu82iW7AS0RHtVLI8ez'
    b'9uR64Csi88kltTiRupsagafX5jbjS4ISOm5+hhLS7ABR46szZFIzj0Cj3PzG5X8vE2VoEyQ3LD27j46C/kyH6aLKqo2J8vMO4sLBm3tAXZKRGyMIWj/ZK3Br9MyYFWUc7ZAjKUk/HW0pD/umwtaYSLDnEoFtB3lLzIQQHbgBjlYYwDob+eeuaLVRKTl2/hz0+wrJV6qwad8En1oZPXGk0oEHemLhXcVCs65zdBmhqdlzvAYB7VNGb/wUYytqKj7XPJwCiuZRio0hZUcdmvScEBSnfqPfqC8VbuzgHut5q2iyozTVxAv00b55aIlxwk8z3SeLDnbr3/tNVIj5tP99BjlZOJh98WfJUpaTiOgaTXBGl1uLPkVKFQXPFnFtHo9qNcLTo4cT8C/S61MuZhC5ZBt2QgZA24PSa7L1Lt7AACvDU0q1kNXL7aTfGmX1wqg/QTsj1HBzq+duE21oPREdg0BBUl7iU7hNL5rDLGdGw9GB3T30Jo2xXRbRrVEm5JdBPSABiXFFoIeYyPaVcgTkrOUAPpO7KWcPdnP8tBJ8jsqlr35RcR0KTZDD/SMJLvqVtQBwKsBU/qaUBi53UM3Lr3Ys3dbaTOEfhvwUXG6qjB902Laestn9TRf224/VxNapY0Of3fDd5hGhV2qs0SPL7yh26EoM69h1NKBxy4dElp/PNvDyuFGLClg0XM0iliSn9ov26lcHvs9/EU7L3ptBIVdqPCeuGm7ZWrParZGaB6RMmtSQxqYNU5lMn7oPFej+Oxx3FsrZXpl9MV1DH/rWIkwcajwtS0EfcoXrCk2+AHGuwQxXM3qv97Zic/Si/BWXwutEcdloqak3Iyz3fPuE2ViLTyFCqEkFi2+FcCvGWqM5u7U7W5aKBR36QocZUeVZdorNU2BxD2o7Fg2Qe5KHuan256uBE937S+ECMAuZZ0OSYjyWS2eFXcDtPm2ujrATw03UfSiZzVtmcLBza3n6pRmTMoUe9PmduvAM+5r1'
    b'ZgZo6A7cAt44kHyXZeLkZAS8kjRGAWQHB+fbe3DBUV9ws2VIWrcPYesGyLRzfwqX/2Xqum8NDDvHJNewYfVxUf0TL2A0nbzLajjvDmPVxeiByRW3UdkwFV7NkTDci7/afsbSyMFrAYPEv9pC0/09xK5/3V9obuZnsSEcta2Ij1uBOtKNZ5ZWRZkJZRHuzN6lBRNQ41swPRy+f0Ua+0xnsbd11Wt6IavheTbbi/CdmXcJBEAJmZh2hw3h3buqAtlKgQz4k3qzFj3w+icEbUejNsMzj9E9v5VTkl5lw2X6wfAVAL6zpwmwY6yNipK6XAedhFy+gXx9B1nNE4CEtFAQWIHdYVvmt8JWgSnoNRgQwdK3NiEzlQVPSDKJWZKm11mLSu+4msJFopfnWWDrPos8Ca1PJXgp4KG4KQHWd8b1O3HIrJXB7uCzutL2vZ0h4cnsO6DzDB6ASedKMfjr2+TktrZuRJlj0Is0NVDVJWNqNB0znGexoB1rvAkQG0Og8S+zaxK0C40F03ZNdUV+SZK9xXPv+m8+RrkThQgBc6sKqetmJr4f6Xm7S5gkmiGpGleqPGs56QIFIa6hRW6Fc/iQpv61HZYFWdeDbwDNeWMyZ15mopyApOeIuAKPeMXS3i6Tw9YOVAKyeo6ZIyDZCxdr+0hZUHAzVnWiVCYUmllb8wLHEYQABbOPTzceN37wNP6JAItVFLsAMe73NZNdETbZC//1eFTIYTdplXTZfQWUI7y8jH8ZcCIdmjgwo1Qs4WfAbl+gi3qI++ZISbLyOOeSUoSgsit9Zm01hXkkBvPTyNqfAote457c4yt2SrHicdrFETKMlGagjmbiBUlMZq0XZK3D75Q3sQP7odpup8KzpGHIkIdOQAcwQlEkF6/qrDUhTzv06ORZ8MjUw99kn9J3+BWpGbiWJY5tTxdRL5+9Qd5MUrurCu+tYfSjJMMG90Y1kleU2KvVznln+NmafZ4DDfQv0eZW/o4L7w79UyW6'
    b'Zeo/G8gOsnl+PnU4z+zCKNNCJCg2lXZCeC7IbKlLp4taJk/df/oYPBoOkcOELE7Szt0b5GLdR7a2gNkCte7yjX9H9rdn/vP90uSW6ZEQRquB0m1xguPUjcp8CYyeEjU3dMz9/EWQ3brOdFWtSxWD9G0eb77LY5rQ8mgx9pcOeD09eALJKSYhH+VMCJoMuRIOU7+kRB/l4vBcr8YUQK/wV7juu7zv0uGqwuyJQ9LuRr8SZHZrOhJEPP4gI36DCyOtndoX0glXIqZ8kbsxxHYBHVrqfjqrSsTRkWYBee+AmUI3121Sg3IwqSHDl+s0Lvw7hNcEZNYrE+CGCwC/wIv4mgmF0YnaY4d4KkUa2uLPMgOEQt/TUEmVZ8zeiozAYYG2sGNDiQ08r+jnZUP1F0AhvjmLBdfIrDEVa0pEIk4usSmEElexOCmVxRHGaESPmM2+yQghhiur4qkYgJ/iNXx3clZGf3L5i4hZVT4eID3a8eeaaszlLvN6ruNQSWh5NCPqG6pUwOV1ivPDaqQsajMGCZH6eivpprIn0alC/HQmRPgjCLbPz84EyvAlq1G3u67zTEGlZWEJKxuviPugrn8ODZODpygrfGBxMdf4z8pe41GSpWw1Wuz8xz6dYx7H/Ms/OiZ96jZPeClJwO3p0tV8lZOjGo719/MmL1Gl2FLHIqafS68X8bziGmQxeyFFJjeXada8Nmtce9vW+cKiTQ3S6KwNJr1tLVQQpRda57islHXjhTCi5tn+uBmIjpFSRXWoEeuFy7tr9iCekzwUEGlAYBQTcuCc8SIdEaiZ6cJH396nw/yGuWFtvg7TFixox/CwMN2WVgk7nBGljDqFzjH0bIS3qohQZQYQ6ePL1bLLNOC/4F9IrOKi9xJ2SfgqSm5n6lsBIkYYQcaQ6tsZRm0qAS6ZU69aZZ528TBsWiJkqX3zjYRGGm/T75tmNSiJkrAfqroOWZrfEnk9qn14GtbO0NWazWfFtikyUB7diwE1'
    b'NQBemrurort/hdPsZ2pYmWoF0J8rS2iGiXYnF1crKz9t9zm2pWGduqfdGolkq4smBL2rKI34w//QHJLNYdrO/TrsLgO7CDwYU/VSLIABp1afFZrRNTSsmHVoQuCEdksoPMAU1sL8oK/KV4jwwJU5LU63HJL2SX8i7uvTozycQzM2CFD4UzQTxtLnZu+BZKWKTjNKHAtYbhk+aYF7zcb7zuUaZ06wRT0HaWVzrGhClfhjLUQcEoi7M4F4D89gzPYrY0oW333VxfNSkqwSH85AzkvQe4YnM7JgeGQTP/jUnfw+0s0eDS66Xw1mCCt69heKbJ5fLD6JrYRMeAdIZEsiYo2lNDP/akh2fSb+YUrcXBb8QvsPehr/4ig4NWLZ+ta02ykw2E7GR7ithlBNb98nlwURyxtwEOqBgrxta+oHCdRfFOQXaZXXeS1HyMuBzFEPY/p0jQgZJ8GJ1EBCE5hYWTSw9oWLmVRBpX+E5MLBEvoTylGtrCxcT5JMw2E3ud4OhmUsLzylznMCYS7BFaVwPXFHMZJIhew/WWpuL7IZMHtf2A8ljr4GFzVnovc39biKEI/DTBkwWkGjQGgHEyhTt+cIh7rrp1+NEjilVAx0S7uGrFX+RbkOlI+JJlUvm5r8pVlX97b85eKAn3DSbsyqIbLOE2mhCuw4zD0FdHtz6V1zzK3vldoGLi4epUidlHBik6VOdrbAMZZzv/J8W0HH7Pc7VouIG4ldHWM3F5Pxtsptbf29eZfljSwau/Z+R/XIHc8myXlvvFZgwxacKOJuvegxDqmuVbwJ0zfBYbjPUAEAnw7JhHRpTpGlZMuMWwkLmFL0dUF6GCFNZU0lqbcZ4nmA+qrNLeReNFnhpWak5lIM3crnaHaL+4JEGET8j5xh8WIe40RD3t9QPPr2R7Q+w76xb+YjgXazFQfL22A2j9y8b0ZUqjkPYd142e3Gsh4cUz7hDUYRf6ywiP9pGvFgdAiOwAEm0li0eb6TEb62'
    b'O3oivR+Ea6NDYt47bJTI337gHeUNK1CDDF8VzFGRyt07fVREeqceZ+4jzxGVo50figmRdsQ2Cp2Q7IPC0TvSRO7q0uZYfLu9n5l/4079enTpe+XHQeEmEL/1y4/UKd/qn8WwE0suRWsrrXSQxPIWHxarEK/RPtPWRM3YKGste8cvijsLzZ5vTBgBk5D43TXC1CTkQJK/B+9kNo92+1ugpsxQctsF4GRefUOkGxIEf75CBq3G3czxCowI/218ZpsPRecIMviqo08d77sZ60dX78Lk3MAqu9bmbBUv6FcZblKtWFqQRepOZYUYEZ5dlLNjadsqXdwBQEDuH8oCSaheVF94epkH7hKxjR0xqB2jLEcE7ooD9+by2GNjA6Ly6054WY1N72iJpe//O3MAbMVzACsGWQKT9ITydz8Z+JqCy06EvEl4IIeudxITRC+wMFVMjnoCdn98EtfcDlVGBZcFQyPuHNX5wGRARyqyn04jk8lZCLrhvQuvsyP8+BJXj6DrdAQ4TXjbyNNR7gw4zudX2gwvq6xMcojHZEW913OkBRWDCn7Hb6RqH7TQDPRqfkP8+Z3Et7gt7c5La27Ibblm8dxa6opTNn9CJ2kmXMsOvoHe5MB/fAzAgWazGOTha5RCLW3Zh9DUucmGBdobRdgHMAiAy6n7T8Zd5TBwwZ/O0xG5I7TnsIk0urlilEQYw3Tuy/e3CLPr6uRu7QaxyiBrvvrKjfq0dmVieANcXeBPPrCvkUc6gNAdIqqzwW3jzUyVlWbpurp1DNTbHJ0ehIuI7ClwkU6fm9JAwTKsPvf00tziB48qAq56v5pj8uLYdhBBx6JOb/z5XrNMz2UmbGnfMdVuGszzRlu55bvBSYuTZahwHCGTAsdYMiN/pH1FWivGxgfXAKblNapjgx6b1KL3lt0WnX7iuv9bSm3WXYNaO0+/Fa6n9NIz0nBX55OAX5htmwe6kJgUGX1MVZCqJzGtiyIag1Uzg2iT7aOgxwR+'
    b'u6qg7u7wRHqSGMyDmSItzZzVv8Oh+c4aQdRVXQ9Mywm9iixSmtawi79BXi2/xhfdL9t77qFqkXWjNvHgWXUGBkzKuuGBPfVYG092S8jZtBSCxvbLo6udjO2HxAoo1ONkJgUQK8u7D/dgxFPx6LMxoTECldaNp/uHpHg5Yt2jadFdRlTrBgRR07MJOOBAYt7SsPwvIE+BKG97hVCfS7gbxUhjXLGBl5E0klc4IDDyKwcnkesRU87Iji7HZIUs8EOJNPYAKAV4l9dgbqV86xY+cNqT9xOYx8QpAtA4vIF1WavOsStyNs1ks+475w/vWJ4EKGSma96+zCG/U+9eFieAs7hl4Rj/ibDFv1OQry08D7RF7noys/4M2q5RSOn1hu7ceF5Osgw8JMzLKpNShHkzT+9nnvSUhEGhqRTE9iAewLx7jAq0QjkSmc4I2c+DUPzK75lW6HvwS1rnvIMeXZyhor+f1kOoGyudqgjo8sq3fC3AYMA7gyRbW41lsJ4/ohc6T4203lFmpAbvbwhfSOW7PO2zodtpn+LYpmRHtTpULrrqDPgbtce8CGQSR9WeHrEfA/Zd+rDpU1MWjNdR9/WEYv/FlgYDWdluVX8P9O8b/44k3olwwN0IiC15+anP8s8tWzqIMqeVYXjVFlPNZvpIYco8SgR+9aejFsrQzHkPxi+0n3kvllVv5b0jZ6FQRvMh8gdzHMZ+O8PhlQhrpZJhWwt33Fqe2s8MJ1qsy+3dez8aOnJ23HUSGCYLU2qVsHZv9voD1lqXvketsk5aNKQYOtMw8x+FNDDURVIaW0J/3OJctZdoV+e5us57l8RslidlliARtGPXNPXjCK1Y0l4i+6ZM6RKhWOTyp89BZ93f+G3TwdPVdNJwPDoM9w8KLm/WWhwvibChTacS6LEd83bxx3X+a2R271uGm8B2ALiWLaZ6VHYGHLzjElP/nZdE8tD4NxSDUZUyi68Nlx/h8Mp+CAnSVgT+Z7uwR8lv9S/j'
    b'miNxjCB2Bup58M8dN37f0dr0qpgJdRzUwNYKLeHmJp78h1bCR4OXWBEkhP2ME0kUNCR4wJPECweoyNqurpvFlVDjuXv9qLFJifZRxSjTuv1Bx7EE6MphWMs6R5R+QZtRDur8ibBI27fpJoBfvIT9+9ey1Wb4vDV7CjxIQmiCP5zwQjRDNOI5OesqF0roEO9wWwDnoNzEdxZk1kSskavn/E8eGN3EIFEHHNTPe2Mhu5q+bLscEQADIB/LzKYWPV7+u9QbJPBblnYqEpkNi0OQiGX4CgVGQ47zBiztcy0zcAHoH8EBHP1td4Nvsn79V6vdIj/InOViWkTRH3LNggrAMaf3TnaGhC8LIHWs0CBKC6+fO1l+iZ+rINagHYu7Yx/NH0r5AdZu91NRAU1UhJmzQGntlJ31eoqxMc6YNx+XArUspDUM3oS9dDDZWAdoGpfLmqMjqBNzmPYoKdOkIIkrYP6sU0cJxt7o2xLfUgODCBd0uuKHVXh1t5HbEIEnvdZwpSf3qedXgAtYvAKyqIGU28ByF5jeC7u7tAege8FQXRvAByoRN8AUxQves7b9uAbebSCrzbLE/yNM++UbGIHTbblxCqSvbavFWkwMMSclrbNY5qBBjWtaUObgyeMVlO1gZkAg9Gzn7jgOlZJC4eA6NODW+zbp/t8mHw5s5BmfDIxWErzEaVbj7URfRqjPZgW5hdqlPDGP5U0ZGuwdzLTL23SrVZ5qzw5bj8pLZnExdukc3oKWW0DhBHdCvrrh/NUZRmFDhOv1q+iFF2E/jCfx4IRD4HdIBl8vO3xPhc0TTRkpoWTAcOXLOeXBbfF7d4MVWAeDDhzbMu2opSJQtKYYwM8Wt2Qttz4/zXSuzTq3ut+V/S4ti9vy7lQr2QAq8nZNj3Y67vqaKlb7XqJ2XGwyLMzsZ6XHpjQmwMGqMlmDqA1bWYHQVw0vbjsEgleyPlFpov3sxsiVhBIvXs6ZedwLkugpIBTJBMcpb/8bl/2U'
    b'BdoHmzvzy6sZull28HhcF06DyAbCtbu92FKtQHnhmijMZ0IETi2jPEquk4QmZu+gom2cdS/oloLJAVdUfgMp4B52wmcafFdV1OS1D9sUC8WLrbnIeelHeNr6DNjBMkyKMJXfSik7gdaGnwDQHbpgNHS9LjcrLjlC8SsxGiJK1FY9IQNi5GpNTKsmd6FtfoCdN3kMpa1SdsuAAkEqJdgt5dLpBnEpXBvR4Z88ABJlK3I0fgqc0f7xjfKfJpv+S6fcE/oH9pp7MgcGqXOJkGFz1SMBeuF5HCM3XNXS/twULo3A3Bgq8p8tLAW+zSwIU1rcqzJgsl0t8gGDRU27Qt4JU4k6B4reRnd6JXCgprLH7tt7GrYHeg0fyPzw+LODJceXzYKVapAyV831Yqvxr6Ju1kdY3Bmg3DsksCPxGZTb2Xk+fijUwnayWBSw4ArJ4h5NOH11uaXBpNgmC3Krh9d7+INcC6dAtwugnrC0SVQUb1UkQMXgwJ2UOJxAaSKmnMswYp8LVcxscdgWz9eYoCiFa2jY30Pum8ib7m9c64gbXCXcSdTq8xTmVVs9Qu1zY0iw2/mJ93uL5EcpmxxmxfGbgRpOWn/N8YGM0ej1zDIWZ9UaWlAZR34VTnB5nlVWNuW/Kbmq74VPoetb0el2NyzFov2FR2reftzj7JJnc5Yd0g3+vcrmTXNgPYwRBVrxJE0Mi2uCm3IPsGxd4UhJBNEr+ZY77FgEjdPMRltY0BTSepqfRoCt47lADaI4xK2F7AKRhX5bENI9hpFVER1SV9220RPVmqFyg2U0V6cDRoFcEPfnyu2ZckIZUF1senMrUeFpyCaSF9AS8ylUKxWuRQihI+bwj36q6zD7G++2F5GJaUIVPDxlagxalpHnOIezg7EZBqSvKw1JattVD0TXAu4T9r4SSgcDIIi799dDzam4lU4XORyGzZeAtN0V4SrWBJlFm8Ho/0pjyfX5WH6f2e3bJihrvIGvqpqr2AOraGgk'
    b'maYDYxrYFQbE3u+TlE9hFmIDZsZZuK/NkpyLA91r792VMcy8sB2ihUXYW2CkeChpa3vvlVIqrrXm03QxMHZlEjzhi481no4RgH5oYZENamfPhypgwM18o4ejPvv+h6CKoU+DC9vBJAvcGqHj9L8tMjLfSCCKGWgcoaxMxy0XGOkFSDBbre+8rX2RMC7BdEWEgzrbvcB2cCK04ldz74pTPAEOfoDUZ3rm2e4QWya6yC98i/dmYSxFWtDJM3zu335Pa4d8cCKKaPASuAxUxpeEeQBgLzaZPRhuORwQ0PSRgeAApPTErwB7sDYZALhJutcVU4uU6NpIkBMjd/6gHX58Dy1diW84w3SDKK85Yo2V5dGD1PjCBvxPDoIH2jvjfbyACdQnR6bEX40DAxQHeLdXTw4doU0mWYjxwX+eRaB6dFfagJMLfFCMbJCOPsyxZYkJVAyqFSNXInplTqghH8cTSLAep9AQ0XPpglDPZ+J5WN1PmR1eQxVvPE2DfahsH7XRXisF0mGpXWDahvPOD4ADqRwdMqvff52Fi0ufX4xqXIC7eFXbsBDB4Zxs+dVonWIGqGqKs1bwwRVZ4L/vtk4dOtga8SRnA4fei30U8lUQf3pysnL7EGsjXWNIDeSnY70lhMghooh93P371j12Qfe+8QZjjWqfG0K/dKvnyXozdPjlM1robQKh3yZO/DwlxM6iVJADUPkVq/xlG4vubaUlBMQevdoxaPx9OBpCnEWEbhC27O8oZaKT8knhdhM8y13BxUcmYnYYtxO/+O4WF6pRqYtdEcoWKVeWMPsHmTk17MHjXCJRnPdb6MwV/99e1KncYx7j8PFFiUQxr140xEvo69AKJn/i6VPWtjcwixuLwGMVNoJ2EbrsYdHBsyv9PFPaEVA5kezsqUNhTE2w21/yoNGGbZvlO8cMRxLBm0lWuHt4DK5d6Hl556bNrOnBjSGKYhLoH6zNQa1uZx/6lkfseEoE14IINvfjkUAV7t72'
    b'Qtl1tCvhbxu1/MAccpvu1E0yDjJauFs2AbK+kALzLxL6a5LtizdscuPw8Og7D95m0Svyzv5o8cN0d3ylEQT6s3Jy+Ou2fpq44EtmsjiKYTqBtg1ocPQxgMpvPR4Hm44cT8qmspEUcPDFUIo2WA1oKnIPVRcd0BKJ3NTOUX177b8sMi9NutAJG5omM7tOBoQp5HTDpp/JF9YBBXzMQOZqCH1exSymqE2+TeMZ7rUY1dZhYdVpGYM2xBIavDiK5BpuPB/0r9mIBx7l/5rN2j5lZmp1QRRupk/f8GJU4MXakNHFklJJnrYGcixwYM7HobII/SM+WiUTfWfq6sL/vppbwxR7FNaXqt6E+N/7P6MPRPiwBEBilBGB/9lSnY2c9xSZhhXl1ia0WsGHjytl4bGkUXJgzQEUi2EgoAqLg2iYRuKHPNeWz9pwZezWhbA9iMBzBVHAz+mdTVsdYqBjZRWvA/PfodVcXfG65ul3l6L/swzkYTv3eBumBpan7OwhCeDDz+7GNz9owaNB/t8fYbKxHotSJfnAHvfoS55lh9ignZRoEX1trx0K8T5dVp6l7TPB6URsm0Wus6UsMwN+bSx1dnr92+6hCcARkheaNYoTbI5Yplfc2dvNT5ooO8ABzFFLcuV4ZcYah2wVgkr+x1s++MmKUkKQpBWryCGiuLB+FduWstYzYptYg9WqDnh2Iv9kai6PaqraXee2PyYXQGYRmU2Yii9ezdO4AR2Yw4Q9JLWheGC6uRoibsz4/gwE+Em7VBFvZQ1MFtNvrM03pQKnLIl7aCd+KsbVgnwYydGCPpJhHeQph1gZizBifI1cffibDyXHDvTyV9SOE3JAPNBiWHJdoGbDJatsXMNIhy9Lp3P9kXCawM3QIPqSvc27WSiw1e2fQ+/5CBSFqOZMPjkeLIpkiqCWLj88xN8KzUZorSDiroHRbi+0xsG6m+5hVhNmoYIPc7jSOmWoZLiaTUDPiG+oEosMN64NMa4BKoaV'
    b'jmcixk5QRGq46PBtyHWZi9+foc1ho2gcDjEOV9BJPlPjGKY1b0bg0bsqLWTVMero9MAfZFBqq3MLcPLGzIOocuhCHyCQhCaoB07G9OymjcQNEQqh/adh4HXm1b1eU3F5SVMq9gj/2H1IZY0zuL0TYM2AUtm+I+ERpUVt5r2crshcnoyP46eT83AQgLP8xTI5ZV+mcCJQQkKm+Iczf+MajsAVMIkuaY0jUq3pdLHrvCS8at3/qmXIFG/qwjXnmFViJiuKqMUCZ9QOKio7lLgogQdmUZTI5inPfDAwo5hv2RIQPh/pYNEyfscahH5sjV/Qz5qgbv/knjaN+VA+d2+MrjVPJhxKniXIduqgfePVA9TEdr1ZlKLb7zYN/hv8Lqr7E2ZdGJcfazxV6t9Z4cJHqzntPHCHQaM8vfRZLuqZ9JUil1GlhVIfpL6JPLfYxpPWjqmvn5jVl+qDfpXxspZbWITfCmqJTyDS3q95mbk1ulYFKsIRZnRZGApeNJfQmQdYAffc8reMaF0i5dGDg2AhjJDZGVZDAG6EEjD8XK6fPwEAYBn7XCAGkXvsZXklMwvsD9OZnPmXTkxfAe9ybMJBX3cLi01WuSY+2rOsFkzO4WFfy/mOSHNX5eIJtQBTgQWS40zbl3QmTY0uKc+tGwv9usYhZZ6+UPrSTnRiqHe3t/igbLllmkwvGJk12HA1NxfRBNx6snRdDCKY0lmqHVxBwE7G1SebvIVQPTDXk3BIDHRZBfk/gUI7AFuLZdrbas4D4xV49rt6fPMhKvPKpU81K4DNcQlzb5fsckilVhZdzJFb5NJUVgZ0JpW8Mloav8Vmv1uNruiXR8jsN2Td7zAy2FBtyrhNk/dgU6VckiXxh33xpbR/poAXQPRIdHowOypZNfnsvyag9sSpcZb3nHG+5oEJAVI+/B4IluyHYgmhNZC9FuYrQmXHehpKj2a0JWB7np/DqhOemGA5xKMDOhBNjKcmdWIIAWNtw0cHUnMo'
    b'WKo/6NKN4U+rbA2jyU9r1gI7mQbf3OojmW2yLMhCjPBjpNlPoj7NJVHB+Jv3Iz8mAX6nyWYoMppUa1Y9uKqFVx7LmzOg7ZS5hcOMxKC/ZHXFTcwbokDmXeOtciirVTayHv1+ovSJ7a48c/vIp141cbVsaSImmHCf7pETVmRK6hjM3VDCu4Yg6XDkRMxfkyPWPHml6TyaCDQ0snijo1SGtNM22rt+i3m8m87rJvfKDyB5S7Wx+aEUFZQRIsd7JquSGxbntfCRHV6R58mv1WjLaKbx4SY4q9qW4HbVp+Vjb7HC8jqPuM4gXeX3STlPC2ygIztjEdsMIaUx3X7UjroWeVOSwlDaB0B+2hXo+kFZ9wv8EAFijqGAUOByBK6mihzbpEhSJtJVVHbbRfsVE8eaUVy8iXDYfH2yprTOZTvSUPF+41VgpOqGi7rIaoEDUopgEXmteKIIScW6fk2441NxMJJfh9Ok74yNJNAdxAlVDTjPJEVNKbGenrEm/SY4Ysvup7qbDSpru2VogLfELXVgLXNb/K4fzhvdiv2lvUVrN6VObezs2NlOaKKy2iS1sXoYN9gB+UZH3L/h8R44s29X1NXBfMVbnIC8fEMYqy+pQzdjOegMUWh7eFbx63Y7NcWEGnBN/7Dq/84n1h16N5eOWCA1OSg8w2CmELqG6tb1psABASV908MbULPOMnBJ2iaw2aSC88Qilc2ae1E8gx/ZwnrpGMFAVmC4pN6PGvv8YkEppmVpvJuBfxFJEz0VAvzSyWsHoEeBFtFh0yvw+eHdELR1bgc61K4a5GP3e1/GfdYhSVnA0Hjq8E/WPJwoe8wN5Ok2+uepz+ojZXJ/pDjABvK9dLWKsT5UbtAfd6a9GOefHj9Rqxg8Z03tQwbcyDfOM/Wn2u0GO3wsq38YS02ySVH2HFNoVKWwyJwaZGJ/uZhMkJgnSvFYvhQNAxkRbgB+ae06L117nE3HfIlltSTH1IQvToWBVf9gg5URmhcC'
    b'qHHDhNpYsDb3fXt3+8O7mY7KqgcdaJTt6trxwqhYzGtKQ0H50Ftcp0G6eHuUj4SnSF0qg16jry1U09OGxZq4zu2uBbKFzR3KRKaA/6voZevaLRKUaT4azFB62XyOdEC41d60D69UB8gsLMar+3MtjeHfvyDycH+dwf61QueyUd4Sw6n6d/5MolPBAXVYdBBYfXIzOs05VnnYxkha1ShFIU7uJCjbp0C6jjzGw1RMEhQ3A/pZ3DZDlHe5adUXuOU6E3KeUZple9IKvCVcCk25GyyVEfn0ExWrcEysGZ3wk4LtDxAEtHHFIW7FAI4lT4/hNsY7yZh6U4HLBD5+c3Zgojl9FIjjyGpUG0glPN7eIz1HtOiAe21SFA56CEiewFG21KfgcKI9snMIDLMK5C5oO/MVJWC/G4gZceM/J5GHxIBYlD/m09MA08kKgI4wwidK96dgWLQgHXmKQ28NQx6pTQN6E/q8s3d76XzkAQIwPiAY2Qe6UMJRzH+sMtKuEnhJHTZzT+V8LA7CGei/W/d4zv3RgyQHEfALnLpPLK6EGvOlcz1XXTiniipJa/+kZsQp3HEUmf/8h3zH5hiRvGzVeMxrQWPvLX30ctf//tNfZzbLlXoQf0c8qtIIocaC/CfVN3rQn7VKT5UWzopNFiOD7YbjSnkCqSTre2lWI7kPyqmfqGi2DO0NDL+0va6zIEGuf1lki2zwLKKWoAg+cgP43tZnAguR9W+CBFfluWjbhWDirJjfxHtiJZFZu4mCJVTzBepHitW2oZxolvcIKOrviFUdU+9CasCQl17tMPCXAKkraqizju/i9qW6TDwdLtUZbwrcxALv6DMslCDN/AGX2BrS72ZBCQsVjyRR+LvZsVEg/9dRPa/5mb4FPOK0hrpGt45RKw9qy+mp464QT2XEIFSLSc1tnxR5RjvrEw1VYUD7NK52A5tui7E45DlxY+cLAZEwDJv4u5b6j5hQ75G6OCUATSPt8KWc0dJuiCaW'
    b'22TZjc7Cto5Xpc0P2VAcIkArOUdBG10tanoctAGLLJdsxx6nWVCtSo/ngQF7SyBSV+U33gRBjyy0kzhr9azxoYI7jdVo7p+yphRBPc/wpsPOIzf5nQFbwmkXn5WhLT4Y5EcduGp8udO0FNLUiQv69X18LDzscLR67ITBxP9t1HU4eCEl/YUkUJVdSb47rgzBFzH7cYI8k2FOug1msdnIN5VqCHrlVExHfbsMkMFIj4U+bOI6O2CB0rTinhwbWD6H2/YNfB0xZXkpGAZRqF8z/3OJsTMxnG88Aj2PWUgg1J6EB1ELoh2wTN+7YWMWZaICSkOW0+HV96xLmppWfii6OOys0EZCwtvJdWd84eEoRFtjwWm30IUMuIkd4ANhzyxNDw8sh6O2lDIPN9dlDV7bTzgT+dhl+SMnSCG+sfXhEhLIn0cExAWHkZGE4rfkoearGLAXY8+DGzfsCo9TXqGviCNFurP50T5IKt7kzRN/BJsiEyKiXlgawQJmHeuhEdrGxXOYlBjL0J1PsRojgOMJulN79yO95tpILa2XEz7LDxcTRtc88buM4CyLzPyYUyWbh6CvDBokqphafZ9HmF6HjgNtCNnX3lFStSH/ZBJVt9aKL1YrG4tkyogJE6djLg2vUJQQCE2yjr1Vm+tZHH0Quds8P2xsf5fIqFRqOB1qICkMYH80Pj3WBhtjg3eqcQSEBWaMUv5Gug8TaFjotwZ+VuEpJkYpPH/nKWd/yAcoQ5pzIP4bUvpQAXFeB8/cgZnTyOWi1B92j5WbsuX0KLHyjrAMc7/QtW/WJcDtjLcnRpm0U7RokEq0ECPVOFWi3ij2pM+zQEOgfwhLictG5lrARrf+ed3TchBJx0A3XVxM1AKrnWs2ltrWyKwnXiKah/LTshy0WT7IgpCdINNaKUnkqEpINdVVU1SFgFJc1uGGEMHajVc1NfPLf9EXgsQPV+3ZPscu/K6QZWlqrcIHVUB6DvRNe0IlQ8uHnooeAX2W'
    b'kj25OkKsNrBZgswEE/18zOXtEMKRuRGPvzDrc6C9pDDDPNuIdKg8EcZcQQeFEXsIZsaiDk83c96T9HiVRmvVVC0+zo6JtAsx2aWvuRiT4O1ZWEHvSyEt5PKPXWYKQDVJnOYJZGy7QYHHtVeS7W6YycLoPUVgbJneytEECj76rHGx1MgFgiwl0k1u9PC6Q2DnA+uFcnJl12ett8BGVFHpMb8BXOmsqGPbDfXZ7x1/dnZRDfNoB6uRJ0f1dZ9eCcnHVdJuk8jH7AHP0iqmLkTcZaxXHiL5OSn0q59o4I6+ROLqzdQmBbR7VlkE9lWic1010twGOR2M5TWGHoPQ7lYGNbpYM7X5yvarJWT9vHRRvgZZ6s5E7q2PM0dTjjeSdwAYE9nDVYpwg15xlxdzPv/nbVRzZ3YZTfvHTeeI0z3GN9100FeW38hcYc/G1KJ1w4IHJj/RTFi1xufTpiktpm1l5ZlH8p+9uEFVR9TV1GPVHE+5A3+JJsqiZh0D+8DUjaK8XgYZHtvzUHBrFcz6IaPl/GwDtTMWJ+SxYBFXV5511e1R6SEAHyLET/g90GNnfZG039HtfPOlZibEpdYt2HW4S8Zzgr5J5Yj6HaZZu5O365rW5aCKXKezedvnflIoY3s1WbZ8F/Kb9HbJXAfdYke+MhMKWlVPYAxhhZsBxQkoSkmZUYp3t7g8alyDSunEEEN5hlsbtOyVn7kaVQLlvf7YTL6SFYPnpklL47Siw2K7+1USY+NiNH3FeOAEgecP3RQpE670JzS5ayhyWmoRry7Bc5MV5T/yKxaTSJMVQiXxO9bEs4lmdLjCHrhvSa7FrjidIIxYONxJj/DTA4IvanoY85K3wLuEJejX1ckMA3SIEewLN7pShdMCf2xu5IAGgAMY9fKnnBkrNj69C/MKY+80eKkQLJECfWZKnlANiSjplIApLPpesdnFpRxyk0PsPn0gzZeaziiI7SxsqwYbxCTm1G/KBSuw5H8aYHwErMSf'
    b'MbaDQ1NlgFBrJtLLFq0mkKg5kfMkpgE1fB+TohCgI8zXv9CHEXt3MFj8UY/W08V7ui59tkzzo7PhOTXV2OvnG2dPkiahT9xj8suiqcmk4Te6+E2tRKGH1WubU5d+KPu6P7EIWkgsEaMTjGOkOZXpkTDv8EtwHzv56unIq8tNZhvhP36G5PrAtpQlrVvVa7BBUybm2RuSfm970RbYnfedlmWxq21PwhQahRHe2Uf0+pn7DrHoorbfm3lVSYkVJXRbzIaXCIIX55cP2hC36vqwAtYA6PiYnZMA0yppNjdbesgQtDo+suULPvUQPIUOShKE6gi41HWnbY+b6E6t8AUBKSrUBkpKWytJdOqrto3Qt8e+MEFDEsaRkC0JrixmGjVmkVpw0p/sj0cVy4/mLi1x5hAC8Ua6GoTp/DPfeNq2R1gw44S54aSdvr1I5xd+crULb13f6/HPTIrZBahXnqRje+uT3qfNcPjIGWJIOPUm0D3Rq4quyd4WX9uv1VBMG6HPBBMtGl7mIOrwhnEJo2Ao8CDCztRaxgCOqX2fybzi5UmwpysVpt/QYMiZdJfKERvus5hFqys0m/TeWyhAKNja/BrY+1Qvg0/SYmyv2dvbqOaHMGTO0Lbx+/Z5x0D8qKJiXy40T2/lQGCXTxkLmRUsJdKtFzHfSlLh0yHmQ32MQArnWVUOip/rygVuH0HjtaER19KVVINgROuvXfBMRRqkdGt1ed3fG4wh4ZvpIiLli9AmRZSpgdl0Vq8R117vMWWEAWkzsm4g8rEnmZ+u5lV/LwSGfa/yrvyDzxYdXmgKqpS1cFCQE4LpFBocLb0GXMflJxi5nSNzxt6an+ucAeMOXQTWj+mAst3OafctewI4pHvM5Htcjfjp9CQImoSd5SPgpqybGw1vMaV5m/kBt2uEzCaAvp/S7fOwngWRyk2JQr2f1Mg71ZukVuOXTw0trd27njPKezXh1xIAxqQ4gr1FnDl8rZk5rMzD7kdk0Cko'
    b'lNv2ytqyL9xRPDwc1E76/M8w+q0HYvLac25m2WYxwaYBBuun+4KC0hZMt2B6EATvdGpmFXdh/Bn8pTn5CVjpI7tZ7v3ZtPd+3gk0DW4l3hmujkwdDPGWp8r9EGq476cM7UhSy+byt/4YkaXhAzvji9h8C6szdGsLBe3Vhm9cjLj/9Ou+qjmt5RLfYLXVzBu9zHmpH0eqi+kev9kTkRc2c+JclhaOyFuesmQ/QhHQdHclFBG7rzL4ceQ4zbTR0DGscmNN303GU4fBWbxChXjOVyX5yp/Am9v8mVcgOgnIjVyiO1nxBssewRMaF4wmug7mzJ/OWyF4vvP+5RQfY3pcl5vGQvB9X8/SJeWJAHDc68o0BDDTVTS7vm9j8hLCR5PJcjLKpY74hvutRdzHviZ29VuaWeMFXL34SvOHl313pJ24VpAGiQ70y4owhleoxArlc/ADR8HMcZEF1MAOzha5fish2lxqaf2mcCuqaA5BwdYJEHIYc0NcG38kFOPmyAW5RQjBNF8VVTLYNCDaPE7MSXu2r9jc0LKaNni/wVePHNcWQEYPcMB86GZOsbAfmFs9PdUKD3OI9p+8CZ4zuGJL12fI14+Vq39YfgwbsEZqLeMAeSNmxQB/mVktDZNaXbDTO8wL2+BmyIJWhuHCnKspaO9Gplwnpdmv7u+/YdoM9r+AY+jHyC90FRPzz8LR2Yd8CpNVpdC1Z/2/lj1oOBkQm7LSXeeCc/E6OGVgRDa8A9LLB6oiU5Q1ufNUyYMkiH04XZGExv4NjvHel0LeXB5mbGmDKqHFOSyx5TWBaU0tDmxkmqCeHhR5ROS/AhVo7BZPBw2ycto3rHQhU72vs6ZKsJdHvsquL2i3UELMzkYTUghlFdlXJo+BoY0J3lTBOwvnauktXKKJwxpp2ELmoeidd3QQs1fa//aj0FxuSoITRicyQO3t7a+B1Y1d8pP3/Wefpvrwfayx42P4xrEIFLxcUEZtqZnUpM0xF54gmtm6'
    b'Xbr4ZW3vFA5jXSSTTU/mSp0zgYA4bIKBWDg5kc0otM0vyl/Y749MbWqnBNJ02SkHJJuqi5b5t/myCh/3avYBjnL4Uk7o/VdXvJPjs43fIr+tJ51JHWDG+oHtgU2HtHqPOQcN+WX5CNrO3S94X3xdeivUzc3dAXbVaCOcH/F/y2J7QD0/4j+10aMlgnl9ZdTl5UJpMJBRZhPlrkBp9Alkg7YbArACzyh37MXKU5gWUtGh/+58xB9kXBLtD9C9+xj3l6BuZ+cS8HW5YbL5/9OWmc/DHsFi4xMOjwnQxrO6BiVukXNO5ivdeAZfFWwOh5238iLYbQb5CtflVB/NwtSy6lGPLZ5+su8rLIIXqJNrPhSwyR8uEROtcXDPE5S2l0kq0KldePN2rGnuPxgJdt2qKymHLAC0JUhb9YdEWS4LNfku53QVkXG1juwv2Or5Ke08CBEOPk3WOSZLmS1Hl+AXlin+Eeobiszi86bYDbV/HYpFvAVzVtSezxJmlR8nodm+49/jgtxCTyZ8Nz1A134H3W96YDcCWSho2M5kXeKCKTu9ezm6mfvhJWUCYz4zc2UM2jULARAj2/BL3zq/e17EuG9aczPhvgjGBs14ZyF8lOx1YS0qVxrSJZyDO26hYPOMtDmmCqLzDhDqaRd51/QzZdmxLHCwkgGd96UHC11cwkgXs5hETmA0Xv6PH8U15CsHH4EKhtEzfZkPczmCck3p6TbZ8diMITrD6Bd7ifIta7FWxrBYn9tZAnW7fIpk+Hb3Y9gWLoPU7Zwiz5wnSQJ98rqi5t4zsX77zckd5gFs3Zv40ueKhsHKsRUfrKDh9vep89ep8QYCrysAuS4VK73Q4YqoEFinYyubKCqA1BySnIJfVKPKDx8o1tiGAc3g2Ii62O23f5vl3nLEDBtIc4oUY8CiVSLC+L5JnEBxD/XYm3pVqiQaTtczGRV2CgEiscRFvXRmqjh6KTvKg8lYaBR2Hxa5f8jq2BJ8EprOVnkG'
    b'0xGSUItBCZ82PpMUHA2Zj47kdp+WfloiotwHAJVqhe1wqcdN28u3kjDgdN997Nprh9CAy7iwrdch6kxHYoiZE/Hoy3KmASh+79f3QBQTQGIep5l7/hAqlzfv5+TMBvUXRimS064r13v77+QwyPl657wZX6VO8ZuAHWZvNW2EivMQaQWV2u75FbuxfiGirJZLp++RGTh26FORjjOvz/2rreUCyoDqYTVbAgVrNxChiwO7V9t9FkIN/Wnx6q/saeKzo2lutbsxeuek1j+W7a826vw/Ms9n4RyfafnwWv2u4THsGk966W90zaITQp81/i2ii8NJfRaverzMslmS6zzemrmO6kj/CODBPZ+dZ6z2/7w87Nu1uNRQrmNh+qPHB2BJP1m+76iyshmKDzB+IbFDZJs7Q1xlN78xB9Pwbcr+x+KphfzBpptf66tj9Bky6HwB8HRs87dqylb2J8yJdrwbw8HZZGGwA+VQJEFo297ekGy8iV2tRVpsi2MGu8y9f/P+aJ83jKw0ZYG0LEr9YCMvtmTtl6PxNTzg6kD27pFbGe/0qwz3EfIIye0zdsD8zcKQhPG1ZdSsYYofdVUJ2ecx/F0QmavNA0IrtKD0DQga4tzmeFb4J1WAKW0g2Hgej3I1hezXH6/wL+71l5wZamsTRts0IZz/V7QtRFtBwbpUQcFGvIc5DwjzVKXjLxNu/PGMoXsurF9hpOW0zCgamr4huiSaei0X/oAIrWrmAAmnRjLsYFhC3VJMIwj4/GQejFZCRjevInKCTrFGBspFxBe42oKrab0mi4gGbM+52atgTnNHUXjxyz/QvOTpzWhzeat2B2SM7bK+H18LNtkWZjj0q+ailQKZB6OVSc+mtQ2qgx2iyNmr1CZ4AUOcsO43JMmR/rmEZtcEEhUo3+YzOFzw4jGzsBw/BD6DJNsDkEFoTQzulNTmBz6402HjfkrWVUzdbDcA/TQJmGniXperFlBwG6V/r6preHuhMmtw495K'
    b'Ckce6Fz/WRh4+BoMaWVUFoKBUAoUycGNecLQlSFoASZyloaPXsXUnwDkYYAhTLoXBWIdMJ6VcEIE3QEKah2dgFdI4biUXApQA8nwlo3dqYfjZVauxVD3Dbup3nrl1JQ1ipjjrGlaJpktQ5X3V/o4GJT3hzvWtWe8NopsW5tJO66fV0K9I279JJFT27b0sfzvHz/dbhX4IeaO0/qMgsjsp9iJlnXGHZYRKZldQXKGpxGoFE7FuRCRBhSIUCt831LYJlo6+mYA58TnvIQ0PBPDtvPp9VdGztDaCXO4PUjyqR0eBOn5RJYmUNsXBP9TW/Rkjv4c44+oCujER/zlyUDAgKLYJH3ZJivSQK9mt5Dec+Q+hWmza6nMO3qiB7dPNNn7Va3MKIoevvymkMd3H1O8FLAAKOkovRquktI6VCLVv8TTRMiQ3EZYCs16CE8YZz7hfC/ftW3DhYx0mDawCSim8Tp3PoAbbhRQOEi6yn+9TxCWW+ezrktDPpa/JkegKV+OnJefXEzbImP8zo3mXALq+WkHNYirS+kfsP5PsjiSjOQiHsaYIlJiyIF6P+gKohOtgurmQr+BPcgy/rVlniRbvf8O+BH9X8LNRNcTjGsmLWeJf96APxe4wYGSmwyoHBf/DvPMPbHQvjmw4qDetQDASf5+Yb+USosncSxXBlaADe4VcsvkW2FIkZlxJJRvGSIJkRsG5TTkCobkT6HvSWPAqu2XKyhO3P07+oXwaOBFW6UYFix5iar26FA/SVdRIDy4vsybY+oZlpJqx6Fhd0rmL4unAq1zosCb0SC3AWYWIZlDROD1CC/CdLOPnbHGTJ/nJyeS9L8DQHjTyGobRu+e3zbTDWZfwz0QMM6OpQmLXePwsLkKSKTL2QZq2Xa7wepfcBSBV+H/o/205IWETwidYxuKHX3/P1jX2u63h59M/V4t2FvlyIYkFuSmz5mgfKUaUDpZwH0gRG5TxtcKejp2HP5navU0xvh5p4WgyHtV'
    b'1rvKyv00JOlThQHtg2ntaqrlb9tB5EU6C+h67qZ5588pYmBi6go70qISChOmhQHfkYBw5PQQR21no3HEL5zulyy7b5KkjfhMnNRSOz9iEGaqdTUxKYDMzIrAjKg0urqCq0vCu6+UFzSTNgD2ZgbKOz3W1vKk4KvSs36pa6ZjkCZI1slxFsCcvHSmL/3Y3kGQtcJNugDTVw6n6NjkDTAzTjyyA2bAeQ6Zl+W/vNEnStuEzzWAVSCIgrEP3oUjAcVQigfzQXt/fx8Ye7VwGruihrz8SSJ8JDilo7v4q9+EwOWmZitERyXm9RMrXFFGZ8ug8FEXzkmyE1f2QteRZPfunun+0zBxlU0aDb8IfHfep7n0GTkdQBeBXuefyxOvopRERi2d2K6B1hUonKuoWq99+pBvN1VA1Vl5IHOhWJMeNktzV3XjzuhWBQ4wXy34/VgDKY8iupEPxLIxQ6uGJe/H42NfFYZux0GZ/qNtcI2uasFi3+S7R7F2KirdXhl7zPF8rNrvcw2JHFK2wKiB7inJTp76qIUDAbqEAFq9emBQjx6u7ZfN+1oDQuiAXZBhlydV7THL1x+N6mUYbqd4+QXVp/Uz7ZibFsKS4inTJYiaxQkKvPKNqIqvr4ZQgCU+3N9pl/dCv2W7MyaZYEXaPi0x24ZPiEkeOUbDb5Ed6Yjgrc7b7Mf5eL7FKEXOyTeSAVzips5qWe/MWJVbD8CSYlOeKCA/4lxmVgXU+iQo3B1nxcXSLY+DySHHsxu2ndLkSAb1seu5cp0A6KFTSkGtIuTBtaANpUR3veXsAVem39ChqkCfsCOObgZnosOWHwrKZVm357JTdjJbHAAdOXKEgDdYCYrZBgfwIb94eg8I5HMZXGpYNnhvenIxa/Z3rDMfxw949rfPy3gFGhF2gdxgoZyCMJ8+lRbraESHzbF6FPvThJvmMqE4BmdCbrjM0QGmZIP+G+e7iqws7E0ehAr2hkxFW6ISJgCG5ecAqeASqPTt'
    b'vfSt8SUqmLMnsUVli5sm0HcRukeD9SNLgCrMqGzSAGwh+I6Ip5Ku5IZ1EwjPqOQPDi7h68AtRk5uPwGuqhKiUbEGNj6T28OclpYEG7z/p2rbGoYcEkkfFyw+dIpRDOMgMj4QgjhMXFuT9U+9EvAyK43WqmLF0r3Wk1hsKeyHbRx6/Vky1iXwNiI/HtVwZw8DJEuUu1lwwSwTK1VFAFCziHK4rYTgOJk3RmxD5IpnMb2K/maBoHVX2zRZeWLp3D8k6RLyIXYPpfXN17cF0xZq+GyUTT5U1oQBXUr/kW3LiHdKqLeSI/keHZqujovlzmaAw0mU10/tD/JXLZabyrdVWBYkaYb/kRDfE+Z+ebVDDBAaB5YHhPALTy+jwVni+tX3WKsPBDDarmM1RsNywEpEjXDY9DbZFI22frDQ8oydBFLiGarzJTFlbXfbZabZdaHIZ/HtF8t/APjyStjsX0hEqhQwRyqKnqG28ZPJwhcTtnPHRU9iCy1rkfSPsTXjGaXDIKVG2VT7zIRYd0K7Nv/HanpMfmzLk9j+ZbF2NAtBscWdGKyvEbWkfzDdqOyjZ4RjkQj39BsXGZr9256QeCOFuS9e+hddcypIWTLuLgP33/oDANyhFx5MxBJ+XGbFRHOfvOg8VXEwkULYVrXQU2DRrt7nN8aCRZqJZiq60pzpShqNv1KKb2gyVt+Gpzn7HoKPi0kjud1go8lG3WdJnS6IOXuIeLqCMnq2nxxrRz3jS/BudOL8T7mUaGT6Kkd/OyHUB1H1RDoROIzxjsR+byPHKb/OnhrGcavYNueOSNz9aNRaEU+auzBYkJhTuGukavxsoD2Cysx+0Lt87jXxDREV1cxjpIvot55W3o8vHxWViZz04Xxi9oLGxLpZHVPgWjyolIBU/0/OXRfrTDU5ttET+UQyokosUXzOaTLtbpJWFlMaOAUli6ZHvU/oGYgIZr8/ujPdrIxCliFH+1+7V7rGTePpMMvtTieSXHXSmW2V'
    b'34SzBQun1/xY7sN08VGQ3vUjdZWr2sKTwcwTxxkRgxcuRJsIlyMnRoI1MbjcMnPqn8+zQWc5NCIe9KFyXSl5w3IXNq7SrBfVNPmcJ/j0vac0vQFR0pSXBxpDKYO5JzTzeu4WenCnoQ4pglOe3eGXsSbk/F5Vsuu0AzBt35dJyrLO5W2hNhel8uXT2kPuxrsnDtzC1pnhpK+HLLdG2aUxPSgUM2cHz2D6ksd7nqQjJVTBtF8meyBAy456QuyA1pyEIc/EodG6GNFfrTgEltA8TSnI2PiWiQFzgHuEpUUkI9yPyNPWhYIbqX5yYb53Oisg1BIuBHbcfz0lRdR0TihDeRKI2nhTHnyxarTUjzxZ2PB8rV1kzzzAt+rbwKgcx8+zenJM+wt1+JfCs51yWX26PJVp5l8VE1o7RU536UT7HeiTOAG/VWcteX2+nNuGpqMzev+482SjqMIlJkRYUZyz9npZz+QVOqztLVMNdktNIwNlPfkupm2NZC5wprImzSuHpI+JELQ7Oi+hjPfA7P3pxs5casKYZyGsHrjixmAi/zrK4zxlWaKKkD79GP038MNSzpW9S4LXHQZHvT/lLIJ8w0qwhdG6fSYkcc09YHLIcfWhi+hKYncoEdpXWcmeE7mC1f5hc0/Qua8xZgacDnihsLNjx8w0Wt/kFYXD+QePmvRSDTZp/PQpxxjf6Z7gzdIm1JJWf3bih8FP7IWxsZageBJYKCD/dzcIgU+d6NwADuJ8cjLKEN2dzhFX4tv5O9wExJ1fI6pLXPNSNtHHBhUHd6E41YOFj077zqGpRifzy6KUsdn2qbW21/la2cqDLxyNOqNT6gzRct5lTjqIW+dluHa9E0P4urmfsF6nW9TztMAYZHd+pnwkxJnwRbE8eAFF1RD3E4x484xSd2UfgjaIrLG0Alrn4JV5vDRJaiAy1TgBP7VjYjrbbRocAfEwD1yYvRR3yt9ljALhf5ocEu8XUPqKehGKOSR0jXa/Gs1q'
    b'pjH7+fQZImav/9L3QU7415sIf0ToDCYjhggiHTqa7zlZX+xS56GwtDKt4SVMCY4Te5EV0jNyZvdLZeClptO9/Uj1roZrUpOgzDHqql5/X+bOlcKIDzHgl8If7DI+MIrHKH54IGDFu0XNH5BKiB4NEe2PDE2aoqBXuXI7LK3slCkB/4C/JkYihWg9DjFtdVTDNsqPHQbLvBOyD4CsqYqjE2kZq1TIEPekeooVM4km9z41ozGZd+JioEBW+qVik89ahXugksLU/evFsD96bCveh8beix9+HJxOdYpbIpNmOl8xVGXt5mfYsA2PjyMFyqV0W1RGNEibfreTgSvC8eW0mBFPnOQwqFXhpFfoyjNt873GzqVNDvvmrqaXhXam+gYqDLm8tPuu08VqkqCvYvtRSgo/xiqPGE+/LLISVJt+Il+9DM8+WVRXZH7h4+E0fESZ5lSqQz2woFcjEYvfhP4fXcpzAxZIRgyovwcV/JMhB82guy3DY+LeiXbKe/MuD6pT2h8Ya/nJa/0eSHdkMAvlm2UfhHgDSkOYzSHpgVAgOgAFR+IfB0ei0PtMq67B6zzs4IfNSr/qM9a6ujhH9hCLmpHR5EsWCY2Xvm142+Tyk71l8GUSPJk4gC97laqkT7ol1dLTfD+WvLeqm091AuIMxSWiS7Gpr2LDpsLryxN5czbaqnHB1X5qk5yk4G0jhWDpponBD4VZhuaMXzLSahAEdQ4MybkW6BsT/3rTJLzJ1lKuQy0Af9QPxwZX4WkShUEU+Udkylt9TimYXMpuaqreV9l9xcnP8CmVlbStJwrj5gUsNp84wYDTk+DXwvpLCMuVEq1WTgqXHrKSyyUr5o3/yIjATTRksVrU4iuPOVD2RUYn6FimcE9FD7l+dRJCSkD1zlmvRJPu1AQblAMDywBv6dxpa1R1XTn0M5httnPo0ZkafyfvnEhjbuZujpPLQWynQNLnlSac6kUkW8GMNImPZpLLM1Zisqip2J/Ryxk6'
    b'pIaCkm9iA46vPftFAR3X0EM/2MljcElflteT+IXI3e6mTkMrJgHIII7YuQgoAe18rCTEEcsVk5qxE8XhhWAowe0R6PKzPSySHv0AMnMvGUhF7W07Cy2GJKo/IDqY3hCAPh+domoNT6WkxAXJK0VLbul8tFZGRBNuwkLt4f/3WGrTPT1DiMYTr6L2kXtCxciFpAj2OBT8Be3IgAcoP+C4+WedRCYGRwApfG9Z03J6VYKlDXs4tMqUjRDeadL3u0coECRJnQSfEhrg55oMwWF1y9Bu+lWXkK2+dmDSOQDpJS+ww4Ugn79tU9KdHckzo1uORw4fStYgnOjUU58hdY/LZYxMo/XKRiwQ8T0VySOqJjHkWokfuwgrxAz1Kfvhdfv0tSWV7syzJGiegmtf2b4m0NANJ3A9bNl+80gMq7xvLFTjkfvwGgQcxfHx9u2xA50OPjgPQ2M8qNqvuypGvkXhNH+83ksCsXQnTEII8gBPCJ7eJciJFZxuHbJqKRqbj32uWmGJVwxj4lybdNqgUyuA15Nf2cgedmfrHI47UMfLfPORfslo7SgfEBfWKSsnz0ixLZDKVKWXtKKfur5GhS073hxkqLSocvvWJQ7SRAAQTiOjyRyPMulULcktKuRO5uWewmhQ0hwO0y06ECt6yO7iAf2dnKAVdlrU0RiwelcTZuXL6rX91HRYfPZxeyImsvQc7+s1a7mDoVfcxTy1BRdvexwBNDAyrOXmy53lRn5mDndEixZKpn002TsnC8Jqz60P15SugFibe8TiyqqPlFZFoUIKGN5nx5q87Bp7g1QAjANLSw6J5/akgXqqez8yQFayIetkwzakwuq3+wPveaTjyOCwtJRS/A+qV367rgQy8qqWmlJqCW9WjlkoL4vGUtlOYcUQssLFtHYVbF/f4N5AeNfPAIuXGIm9c1qLryct5Bh66wGUlvRWbSkjWPEfv73OIDrBGo3xTPP0DZ9Ixu8PtSyzHSMzNQM/z/yIBtvk'
    b'OXLOVmbIDbgH98mt7naYytrBq4LhEoWlRKXuPvjunWDFoQlkLmmc8ywBexKc23wdkgDyYgslW4Yc8M6IEKrArLmsacZPJ3I7+DFQzYkfqC0M3G3aOO/CB/dZ+jWA6f5ROeRXAeVz04XzSX36kRi+thd3jR5NiATZEKHapcJ5Q5Mxi1A40ZVp35zhv6IxOxPWhR3qLQTTwxgd/ss/G79FtRVKirFQOMCYV6ewmdbfsooei7O1jxjyFMIlVLNtP5bmX7+RmC9gkSg3GN6WFnfOz8MkAOWgkjx5nbVbE4PojJQC/ZptnGOsRNCg50AU+0vwCQWdaZDxn8mLNqdZeeHzHTcPV20Q9LVgIYm9DUtHq1ph/Wxyg3PoBD4dZN91ZYj2YYSrqEIjfbIOGa7W75SS8HxjlVotdTCKS+Rq7AQ/eOy8PK04YlYbz3BAkl2+9Q3oSA6E9bycDLRdw6Q+3Ynq2srGjcoOEEAnwxt8MnpuuKdW0bXstOq6URW+ardnJKb828E8Ni2mEUxghIsbcxhNf1RtsoZsh/kJ7kwjQ20Vs2wDTQOWHdkdapK47sVnKP/HkNiLgLF2QrgzQHDlD227Ss5Y+X1fD6p9EQi6VMAcImTvTlRU9ThEzNo/MSxf6zS4EyabcWZv/fzJFWWSuNN7kL76p2a5St4ko6phJZGnO2jsbWVNvX6F/uQuEjYZ3+F/cCzoAzeArKuBL8hR6LN9JFRk2nyWj5JjoFdeS0AP+wVIcTa6h6k1x+8FVdRfDXkZ6DQG06cAyqMqBwhsLz6kWdn+aToJsMiHbVwMw7ZUNK6XQKUWL+MZAh47fR0EUxNA9nL3ydaTqB7DOGUzWzmLeJdslfsy3qTv897/OQbrF9w477F+biDNvZd5vCv5aeWzje2GR1hpFZwPFE9HZAxqNmzGRloRqN8DDICyzRVAA4nDdEzq8Dsg1RlmF0+p+1u+66v+f87HPU8eGgH9gpHsFiO1xgWb3GcoOqtYgBGn'
    b'6ThO5IxRcgeRXHFAr6UMUi5usabl2dF8bTn8HeiyVOGzZdsxTxUhrt4wRYrNEycz5c1MtDfA2ZE0P0diSTY0UTXoPKfu8PQaqFj1YqKuXMmhdvtNY3o5/ETXvOJyo0zdZuOV8wG7mjnPT8mnyr98MGk5BLC7wMqC05IncPn/nF8aAvMvKRNsRee9RrpEsJxr2lLYgRTEU2jL1ovy3FwRbAOactBJ2+CntWC6eudamfHmKzU4whQmYUxxcCfzRtXQVuyU7EmwImeQwuZMSpYDG7Qgwh5tDuJbXg6rlm/mzSs2PkIfC0w687q7c8EgCZGADPhbKeg+M3YVYPIDG41DGYq/V4xbgrq4h1B33QshsiOlRYPmcvmajDGI0S/YF0eCD1k1tk5jtCRD4jpWVFbqdIAuy5CfIOx/Z1zFg+9XTs42TIZPmZ6ONSTS3KaQVlGK0lZCf3M/uJsBG4LCUeFiBeqc53gSmUSec4tCH6QMQkt84bP+kkhEwQ7X76gvR52BBGgMenK7Llo1fZ7vyOfiuP4Fl1/6KLstrzZF5wOv7twdo5fjGMO1wvxzUdgQTdAkNZNNunAkzLMoX6EIFAh+aezBuiHg8Z5XzZcAHrETkS+KJ2mA89KSC5927nQrMpfLbomKuzuFu+Pd2NThgJYG4UfR6jEYhRyULcwzDFi6VQVbTi9EKavxiTgobylvl72lr71T5MLMVYMq5+yqX+RAAsbcdRmM6cvctT7U+Y2r/pHvboCBj8EVILWIyTmDa0JL4xV5uBw0X+8VElvN7fNEIy2AemlhwLZh54EI9AmdfRt/+hqHjXdpwWIqpcd458xBoKv83dHtcCdKZFByh0fgkgo9sOgYhEzFhYp9milwq7ay2SmBnf+e0CBEv8N6n4EzUt3IXy6VwIVtBHAiTkmqsC9hnEWLLcXGbstwNWbLqvyoizy1oMlF1IPtlg4u688hFK2aLHYtpxampwkhxoPBUHfOmO1ucMUWTrFg3m+j'
    b'vID2Ecv7aZ9xJjwOgSlBCBKDnsLHgNlS7dUNrM5qTfUv1ATnpRJi2l7LKYf+D69RGvowMPUJLqHcWJmed1wuKODFXj+IFLoCu1pIrEuWmkiwN/pQDt6969P8p822aSP/fD2iTbiJKFGiFbsd7l9WTrm8sntfJCGe8buqRh0wQQVzjQAORtzbv9Xi46yp5OAOCEyW2hjt4+mYQX832NTJ0E/CQYeQIV4Iam1/DGelpANoseuiTneBo8BAPT0M0hziNN7PZ8U/ClWFKZsXn6R0aFhN8VpwT2/Ta5vjWZTL4jTZy6lGkY4EQQxG6JrvpFHSnd0Y/o1Qo30LXSgemmpeRrZFlkZGDBLyp2Fg2QtKEktUuonsT28o+GfXtrbCnAeiaujHKQpIcRtkugANBSJh/F+er8ftv6QG0rQW3YBy7gXe9yoaSS3Tyw52xBd2RVVudCyMgpmdirEJpWnsWGFnXzno6u0ZR9B1yHeEYl93hhnrlW4+HiQjkB2gsoc/bPTcBEIXHz0/gvLDaK+t/cZz5yDR2JSNevqfAIF+EnG/x9q5mW5w3S562YqQimtP54T0Ww5YGjW5bQ+6OssoejLcB1O8jiOLtXOm5xw7ExOhfJIaqAq6WQWM9v78LyU5qv/TQlPXMnpOWGqvdIOeAhAbZ7dpAYXSgOsvZGMewDeIkn6+3lcBg2NL7WtqlGp42wHh4uSx9PEfuYEXr/lR367RlRXRpoDmk7zo2NvsqGFmsaf2pwe0Ko8AGwj5NMTwse9WFNAJrga1k0+dYTvdURHmiabdv8mTYlJj9/AeflKZYm5j59VuJ7ilmMmwccWKH1dvQ5K785eGMmPPQsXV1/v3i9b8dD5fknYBM5nFAC3c13pst1HHlPfVW7F863vo11FWEdhXU0Y2QE/Omr/4J+cyw/SVaqoeZu/77D9Scn/BNNsuv6BZ8jKp7EYzskJHEE6/N4aC24yS2dhpN5Hky++cZWXgDMtzzLfhDGsDIkEI'
    b'6lYaCO8froD5yAL729rFzvNoT7o6ByA2o4+ahIemjzOFWAnrc5oVybN0jLNVJ9Ojun8Yw1830WUL0H5JE3O5BGuofog3KEOC35cPakFA8/+3aWubBu+yJbVReLcFpulpUw08OdZ5sfXuPlDBNK83uHBqrn5QzeCpIrBHlK3jgpWMnPR9+eyjDmhZFhF6cHikMXsaH93ENJQ0u2HcsC1J35dOdj0WhjSlOt5N99RD1Jy/B9nvRXBUC5lboSBEffqVTi4AaqWLC3V3tD8E9Slp8gTeHCoH6/nCWYWulsMs56qErrcJqdrTkLIVtxK+n6YbWgehmay/KsaTNxELOnUhTQznF4Mnycyj5J8jkIAat4+dZbJuUZeIUK/mgOws/HKQ+cMf2Y/8pGu8KiEI5zsmmfk4/a8jALFx8/m6ClY8S+tKm4r6WK8weh/0oADpFBbDtBbxcyzWwaND8U00F+BV5NlVt4dBj4X05TzJT6EsUs9Bw5JkexWbG9y1w66MjVg9wjmWflcQ1DP4duopllO4MyILzdf/qaNf6hqVorhAd5WN0auh3DiB3XhB5gyrJOSrLQlybnmi9/wisd+ZJLtHlTtuXS+lMW7d4R28M8xSNMert2Al0Gj/dwOD947eKanR/Yw9+n5zluqr1cF/g+OMTQh0kdDqaJXKP+Or9IAbjVKfhLeTBNwfEw8Zh0iGONi3OYQwpTQrMhplkt2W4vD16Fi8q2/vxrlI7TRamQkgWgh/dEFBp7NpF2b12Z3E3kkwXpi/FycVu97Nf0qOpH6IjbCwkhWN6L3Lxrup2jYw7SVV9k23KFndJj1Qwg8373hI79L9xNkwpXszyIshpR0OrWUyts0riH1FNrp4kA2pLyaiep0ySKKpoE0ORzD4N2YTqyOiwGEFxcfl3h5ReydtpblQ8E6nC0bc34vDpCtZK6+ar/cF/EeYA+FDichKN4wA+Io0NPeQ597yFafyk8yvcEH3WF9kJecj3JItUUNb'
    b'DFdq8jrjIpnnmgkRdUywdTkQ5E+oy9FaTdRrN461FByV+z+zTyYWf5crPm4wIC2cayb59xilt5dE8y6pS/0VmXGlez0vhDOoKZn9M4tELPsifTJsGnyo1xxg4ipMGZgKMOfYo9jWHBS+CpZAg184iSpwZaf0LqB5qSYbljsVPKU0Al4Klo8fiEOp+/An0HrJyEOmK64R/KATaV+jX8y514xVQzPnYODercyogJ47bRItU7aMBHMt13pc+2iECV0mT8Q7YlxqWqcABbjjgPLMT0qRiPD35OBH4ab0DCkE8ZchZPODpc8nlmm4tsCE+dOJGpiKx5ntn4YtfFqpxaqeMeXFDNzE4YWpFREJ0zwIehLgYeloW6LZzgmsWTW+r5RiZN18c+BYYD+z3EVPnzsMI188QQxPtuhmzhDm0SOlFV/IPIFwgAYnwoVGhe7Pbr1XJTD20VuXHFZWXTyU4TrwXZK8ni0XiNPmZQwLSLSzmXlAtxhkQLsMH5aJnQ2ZorFvXkv3NqbM8xUxIfBFzSILX0YQLKjSQN4Wbm8XcXR0iS5pgWWdHJWyHSjkD9+JeddRFbPSB/Q0Ze5yvu1yb9SrXNxfiQrWPQmjgUQOTucMosS8qBPy9B4EQyMBd3LfsFJ44VyYjJv06MGixy81GPpYIC8S5ncoqa/HxjLABuzi644BiMrRJ1cerp6d2q5PW8OqBmq2Guuc71sE2qLzYaNHepkO4yDheIRxp4lhmekGFrCAdlgRqeQ/tuVbmycutjyhLjaWJwQ6D5jNgU2prVSZeon/V9wfanm0rzgNxRob/hDl63joz1yhhW1RSqcgq7AoStZWJQPyNWFLH1SIRbwnwp9pwfzzjRMAy/5bVtCYQoM/iLrLzmwrb7JjlyjwpLjkvwOqX7JUe39Yf28k2tugoCOezWSuoBJYKH+2qIzH3nkhjmKgGD9Y67KaBt6lgOG44Br4LZkIivO+SPQ7r+aZJLwmTZcEmDMKIl+Jb/hy'
    b'5wKxy9OqB/eOniZUhIen8FU2EzzqFJ5QOfmIfd+v20C0BWWvHt0aleYEMV5p4I7vdYdvDyPsP1khlMQXBUastSIQMdwTaSavX9KF/zkImn/qeWpjekRWyZpgUNlGY/btms2XS3sUMiruspSj7kcVvH0kMQbbZI4TBuKJOhGwNKyhJCAOvkLEj8sPJd2LAuFy+l5Pk6p90Rmj+64is2WNC4IP3Gl0ZMbqDii4VYKakNdINc4NbDHSIuUJaXZImSk8H+GDWN9Vqi48uXi4HxF5sfHfQpujCgv71SR1jg82BmnzX9iXnP2OlhUkKlGpfwpEnMh6O31cQ4n9vRomfDol2uawylbI1QhspMlrZowIy9whfwjteCC96jCBTzt0ZmfIu7cZuESSUVwI7W88EheZw02CNTC6frsVIwR6khaQm7p/lqALFBlMP6S8ZzA0BypILiRimfNNsndI/BCxLNH/rHwfQd6u8vmjnDHZeAlsnyk3+HJWUQnHSPpX+aUmGqC1j+u5fS7nMBwsSXO/HTLS4pSJAwV4zoYNnPUk04spZB2Cehh6f8Bkq5xPAOcpZ/GRRyi001ErDLWn4jmVj8aobG9OvXULd7KTasg2sLrsZxFgx9DTxUw9ydbdFD7l6EpBnHhkUC/iZ+HHPHBgJdEqBig6258WDryNzQDOk5OXW4rZi8U/w7WHikXF2oCEyDXNSJEEEY9o4jdkXR/er4y290Xfp8x71TrD0eT4LHVjY0+2zXYpmzOX/6G75UbGCq/HXTEY+53PrE8tQuKtTFSD83wyKDYssbSruKlfb0z45kbof7sSHYfXa47xptDYsuzdLLvqFxnjBEAhqVjB/ogMZEbbe68d07tTpvSF/QZ70EShw4Xw5HZylCcfU+5xh0moYXDnsjkBWQfT2BsOog1W9PACSr3te/rMsT4SEpDZC4FPDiOq0A2z3YYA6SsLlUVtcd5s+57dW5Kifbua910sLx7lj/Ix1OWlaS8hv4Sn'
    b'alF3vEuKZ5d0T34fdSErJ4BZ+2j18v/M0mrTj/CPYCDK5eHpo8O4l3DI9C2B+0Qb/XjQDtmt3vK5BmpLcXdfgMXXYhyQ7zhRA29sFnR5Ldid+LYT6IjQUGjkhTq2Dw=='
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


def _fr_install_holiday_logo_hook(activity_cls: Any = None) -> None:
    try:
        mainmenu_module = sys.modules.get('bascenev1lib.mainmenu')
        if activity_cls is None:
            import bascenev1lib.mainmenu as _mainmenu_activity

            mainmenu_module = _mainmenu_activity
            activity_cls = _mainmenu_activity.MainMenuActivity
        # Use a version marker instead of a boolean here: a hot-reloaded EPW
        # module can encounter a class already patched by an older EPW copy.
        if getattr(activity_cls, '_epw_holiday_logo_patch_version', 0) >= 8:
            return

        current_get_logo_texture = activity_cls._get_custom_logo_tex
        original_get_logo_texture = getattr(
            activity_cls, '_epw_holiday_logo_original',
            current_get_logo_texture)
        current_make_logo = activity_cls._make_logo
        original_make_logo = getattr(
            activity_cls, '_epw_holiday_logo_original_make_logo',
            current_make_logo)

        def _resolve_holiday_star_texture():
            """Resolve and touch the scene asset before using it in a logo."""
            # mainmenu imports these handles itself. On Android the package
            # root may not expose private asset modules to a second import,
            # even though the menu module already has the working handle.
            _scene_assets = getattr(
                mainmenu_module, '_classicassets', None)
            if _scene_assets is None:
                from bascenev1lib import _classicassets as _scene_assets

            texture = getattr(_scene_assets.textures, 'star', None)
            if texture is None:
                return None
            # Some mobile builds can expose a handle whose backing asset is
            # unavailable. Force that lookup here so we can use the stock logo.
            if texture.get() is None:
                return None
            return texture

        def _epw_get_custom_logo_tex(self):
            holiday = _holiday_menu_enabled()
            previous_theme = getattr(
                self, '_epw_holiday_logo_theme', None)
            self._epw_holiday_logo_theme = 'HolidayMenu' if holiday else 'default'
            if (previous_theme is not None
                    and previous_theme != self._epw_holiday_logo_theme):
                # The native update path rebuilds the wordmark when the
                # language changes. Reuse that path so the logo's scale
                # animation is recreated for the newly selected theme.
                self._language = None
            elif (previous_theme is None
                    and getattr(self, '_logo_node', None) is not None):
                # A hot reload can patch an already-running menu activity.
                self._language = None
            if holiday:
                try:
                    # This is assigned to a scene image node, so use the
                    # bascenev1 handle and validate its backing asset first.
                    texture = _resolve_holiday_star_texture()
                    if texture is None:
                        raise LookupError('star scene texture is unavailable')
                    self._epw_holiday_logo_texture_active = True
                    if not getattr(
                            self, '_epw_holiday_logo_asset_logged', False):
                        _holiday_diagnostic('star scene texture loaded')
                        self._epw_holiday_logo_asset_logged = True
                    return texture
                except Exception:
                    self._epw_holiday_logo_texture_active = False
                    if not getattr(
                            self, '_epw_holiday_logo_error_logged', False):
                        self._epw_holiday_logo_error_logged = True
                        _print_exception(
                            'Could not load Holiday logo star texture')
            else:
                self._epw_holiday_logo_texture_active = False
            return original_get_logo_texture(self)

        def _epw_make_logo(self, *args, **kwargs):
            if (kwargs.get('custom_texture') is None
                    and _holiday_menu_enabled()):
                try:
                    # Scale the value the native logo animation drives only
                    # when the scene star asset is really available.
                    if _resolve_holiday_star_texture() is not None:
                        scale_factor = 0.65
                        if len(args) >= 3:
                            args = list(args)
                            args[2] *= scale_factor
                            args = tuple(args)
                        elif 'scale' in kwargs:
                            kwargs = dict(kwargs)
                            kwargs['scale'] *= scale_factor
                except Exception:
                    pass
            return original_make_logo(self, *args, **kwargs)

        activity_cls._get_custom_logo_tex = _epw_get_custom_logo_tex
        activity_cls._make_logo = _epw_make_logo
        activity_cls._epw_holiday_logo_patch = True
        activity_cls._epw_holiday_logo_original = original_get_logo_texture
        activity_cls._epw_holiday_logo_original_make_logo = original_make_logo
        activity_cls._epw_holiday_logo_patch_version = 8
        _holiday_diagnostic('logo hook installed')
    except Exception:
        _print_exception('Could not install Holiday BombSquad logo replacement')


def _fr_install_holiday_map_hook(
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
        if getattr(activity_cls, '_epw_holiday_map_patch_version', 0) >= 7:
            return

        original_on_transition_in = getattr(
            activity_cls, '_epw_holiday_map_original',
            activity_cls.on_transition_in)

        def _epw_on_transition_in(self, *args, **kwargs):
            if not _holiday_menu_enabled():
                return original_on_transition_in(self, *args, **kwargs)

            original_the_pad = maps_module.ThePad
            lake_frigid = maps_module.LakeFrigid

            class _HolidayMenuPad(original_the_pad):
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
                        _holiday_diagnostic(
                            'Lake Frigid platform texture loaded')
                    except Exception:
                        _print_exception(
                            'Holiday platform texture unavailable; '
                            'using the stock The Pad texture')
                    try:
                        handle = winter_texture_handle
                        if handle is None:
                            # Use the handle already loaded by mainmenu; the
                            # Android package root may reject re-importing its
                            # private catalog-asset module here.
                            _scene_catalog_assets = getattr(
                                mainmenu_module, '_classiccatalogassets', None)
                            if _scene_catalog_assets is None:
                                from bascenev1lib import (
                                    _classiccatalogassets
                                    as _scene_catalog_assets)

                            handle = (
                                _scene_catalog_assets.textures
                                .lake_frigid_preview)
                        preview_texture = handle.get()
                        if preview_texture is None:
                            raise LookupError(
                                'Lake Frigid preview texture is unavailable')
                        pad_data['bgtex'] = preview_texture
                        _holiday_diagnostic(
                            'Lake Frigid menu backdrop loaded')
                    except Exception:
                        _print_exception(
                            'Holiday backdrop unavailable; '
                            'using the stock The Pad backdrop')
                    return pad_data

                def __init__(self, main_menu_style=False):
                    super().__init__(main_menu_style=main_menu_style)
                    try:
                        self.background.color = (0.72, 0.82, 1.0)
                    except Exception:
                        _print_exception(
                            'Could not tint the Holiday menu backdrop; '
                            'keeping its native color')
                    _holiday_diagnostic('menu pad created')

            maps_module.ThePad = _HolidayMenuPad
            try:
                result = original_on_transition_in(self, *args, **kwargs)
            finally:
                maps_module.ThePad = original_the_pad

            # Keep the winter pad visible under the menu's normal grade.
            gnode = self.globalsnode
            gnode.tint = (0.96, 0.99, 1.06)
            gnode.ambient_color = (1.0, 1.02, 1.08)
            gnode.vignette_outer = (0.62, 0.70, 0.84)
            gnode.vignette_inner = (0.96, 0.98, 1.0)
            return result

        activity_cls.on_transition_in = _epw_on_transition_in
        activity_cls._epw_holiday_map_patch = True
        activity_cls._epw_holiday_map_patch_version = 7
        activity_cls._epw_holiday_map_original = original_on_transition_in
        _holiday_diagnostic('menu scene hook installed')
    except Exception:
        _print_exception('Could not install Holiday main-menu map replacement')


def _install_holiday_hooks() -> None:
    """Restore the saved theme and patch menu classes before first entry."""
    try:
        _restore_theme_preference()
    except Exception:
        _print_exception('Could not restore the EPW theme preference')
    _holiday_diagnostic(
        'main menu Holiday visuals: '
        f'{"on" if _holiday_menu_enabled() else "off"}')
    _fr_install_holiday_logo_hook()
    _fr_install_holiday_map_hook()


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
_install_holiday_hooks()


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
        _install_holiday_hooks()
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
        _install_holiday_hooks()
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
        _install_holiday_hooks()


# A module hot-reload does not rerun Plugin.on_app_running().
try:
    babase.pushcall(_fr_check_update, from_other_thread=False)
except Exception:
    _print_exception('BetterParty: could not schedule updater after module load')
