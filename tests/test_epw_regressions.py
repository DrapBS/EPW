import ast
import base64
import gc
import hashlib
import hmac
import io
import json
import logging
import math
import os
import pathlib
import random
import sys
import tempfile
import threading
import time
import textwrap
import types
import traceback
import unittest
from unittest import mock
import weakref
import zlib
from logging.handlers import RotatingFileHandler


SOURCE_PATH = pathlib.Path(__file__).resolve().parents[1] / 'Enhanced_PartyWindow.py'
SOURCE_TREE = ast.parse(SOURCE_PATH.read_text(encoding='utf-8'))
FUTURE_ANNOTATIONS = ast.ImportFrom(
    module='__future__', names=[ast.alias(name='annotations')], level=0)


def _load_nodes(namespace, names, include_disconnect_state=False):
    nodes = []
    for node in SOURCE_TREE.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            nodes.append(node)
        elif (include_disconnect_state and isinstance(node, ast.AnnAssign)
              and isinstance(node.target, ast.Name)
              and node.target.id == '_orig_disconnect'):
            nodes.append(node)
    module = ast.Module(body=[FUTURE_ANNOTATIONS, *nodes], type_ignores=[])
    ast.fix_missing_locations(module)
    exec(compile(module, str(SOURCE_PATH), 'exec'), namespace)


def _load_method(namespace, class_name, method_name):
    class_node = next(
        node for node in SOURCE_TREE.body
        if isinstance(node, ast.ClassDef) and node.name == class_name)
    method = next(
        node for node in class_node.body
        if isinstance(node, ast.FunctionDef) and node.name == method_name)
    module = ast.Module(
        body=[FUTURE_ANNOTATIONS, method], type_ignores=[])
    ast.fix_missing_locations(module)
    exec(compile(module, str(SOURCE_PATH), 'exec'), namespace)


def _load_friend_nodes(namespace, names):
    friends_tree = ast.parse(_friends_source())
    nodes = [
        node for node in friends_tree.body
        if isinstance(node, ast.FunctionDef) and node.name in names]
    module = ast.Module(
        body=[FUTURE_ANNOTATIONS, *nodes], type_ignores=[])
    ast.fix_missing_locations(module)
    exec(compile(module, '<friends regression>', 'exec'), namespace)


def _load_friend_method(namespace, class_name, method_name):
    friends_tree = ast.parse(_friends_source())
    class_node = next(
        node for node in friends_tree.body
        if isinstance(node, ast.ClassDef) and node.name == class_name)
    method = next(
        node for node in class_node.body
        if isinstance(node, ast.FunctionDef) and node.name == method_name)
    module = ast.Module(
        body=[FUTURE_ANNOTATIONS, method], type_ignores=[])
    ast.fix_missing_locations(module)
    exec(compile(module, '<friends regression>', 'exec'), namespace)


def _load_friend_class_methods(namespace, class_name, method_names):
    friends_tree = ast.parse(_friends_source())
    class_node = next(
        node for node in friends_tree.body
        if isinstance(node, ast.ClassDef) and node.name == class_name)
    methods = [
        node for node in class_node.body
        if isinstance(node, ast.FunctionDef) and node.name in method_names]
    module = ast.Module(body=[FUTURE_ANNOTATIONS, *methods], type_ignores=[])
    ast.fix_missing_locations(module)
    exec(compile(module, '<friends regression>', 'exec'), namespace)


def _friends_source():
    blob_assignment = next(
        node for node in SOURCE_TREE.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name)
            and target.id == '_FRIENDS_BLOB'
            for target in node.targets))
    raw = base64.b64decode(ast.literal_eval(blob_assignment.value))
    seed, tag, ciphertext = raw[:16], raw[16:32], raw[32:]
    key = hashlib.sha256(b'BetterParty.fr.v2' + seed).digest()
    assert hmac.compare_digest(
        hmac.new(key, ciphertext, hashlib.sha256).digest()[:16], tag)
    stream = bytearray()
    counter = 0
    while len(stream) < len(ciphertext):
        stream += hmac.new(
            key, counter.to_bytes(4, 'big'), hashlib.sha256).digest()
        counter += 1
    return zlib.decompress(bytes(
        left ^ right for left, right in zip(ciphertext, stream)
    )).decode('utf-8')


class _FakeThread:
    def __init__(self, *args, **kwargs):
        pass

    def start(self):
        pass


class _FakeConfig(dict):
    def __init__(self):
        super().__init__()
        self.commit_count = 0

    def commit(self):
        self.commit_count += 1


class EPWRegressionTests(unittest.TestCase):
    def _backup_namespace(self, config):
        namespace = {
            'babase': types.SimpleNamespace(
                app=types.SimpleNamespace(config=config)),
            'json': json,
            '_SETTINGS_BACKUP_FORMAT': 'epw-settings',
            '_SETTINGS_BACKUP_VERSION': 1,
            '_MAX_SETTINGS_BACKUP_CHARS': 65536,
            '_MAX_SAVED_MSGS': 50,
            '_MAX_MUTED_PLAYERS': 200,
            '_CFG_THEME': 'BetterParty_Theme',
            '_CFG_WINTER_MENU': 'BetterParty_WinterMenu',
            '_CFG_LEGACY_HOLIDAY_MENU': 'BetterParty_HolidayMenu',
            '_CFG_FX': 'BetterParty_FX',
            '_CFG_SPEED': 'BetterParty_Speed',
            '_CFG_HUB_TAB': 'BetterParty_HubTab',
            '_CFG_HUB_SORT': 'BetterParty_HubSort',
            '_CFG_AUTO': 'BetterParty_Auto',
            '_CFG_MENU_SNOW': 'BetterParty_MenuSnow',
            '_CFG_SAVED_MSGS': 'BetterParty_SavedMsgs',
            '_CFG_MUTED_PLAYERS': 'BetterParty_MutedPlayers',
            '_CFG_TRANS_LANG': 'BetterParty_TransLang',
            '_CFG_LANG': 'BetterParty_Lang',
            '_CFG_TEXTURE': 'BetterParty_Texture',
            '_CFG_TEXTURE_NAME': 'BetterParty_TextureName',
            '_CFG_RECONNECT': 'BetterParty_Reconnect',
            '_CFG_ALERTS': 'BetterParty_Alerts',
            '_CFG_QUICK': 'BetterParty_Quick',
            '_CFG_CMDS': 'BetterParty_Cmds',
            '_CFG_AUTO_SEND': 'BetterParty_AutoSend',
            '_CFG_TRANS_SRC_O': 'BetterParty_TransSrcO',
            '_CFG_TRANS_TGT_O': 'BetterParty_TransTgtO',
            '_CFG_TRANS_SRC_Y': 'BetterParty_TransSrcY',
            '_CFG_TRANS_TGT_Y': 'BetterParty_TransTgtY',
            '_BACKUP_SETTING_KEYS': (
                'BetterParty_Theme', 'BetterParty_WinterMenu',
                'BetterParty_HolidayMenu',
                'BetterParty_FX',
                'BetterParty_Speed', 'BetterParty_HubTab',
                'BetterParty_HubSort', 'BetterParty_Auto',
                'BetterParty_MenuSnow',
                'BetterParty_SavedMsgs', 'BetterParty_MutedPlayers',
                'BetterParty_TransLang',
                'BetterParty_Lang', 'BetterParty_Texture',
                'BetterParty_TextureName', 'BetterParty_Reconnect',
                'BetterParty_Alerts', 'BetterParty_Quick', 'BetterParty_Cmds',
                'BetterParty_AutoSend', 'BetterParty_TransSrcO',
                'BetterParty_TransTgtO', 'BetterParty_TransSrcY',
                'BetterParty_TransTgtY', 'BetterParty_AutoGreet',
                'PartyWindow_Wave_Colors'),
            '_BACKUP_BOOL_KEYS': {
                'BetterParty_WinterMenu', 'BetterParty_HolidayMenu',
                'BetterParty_Auto',
                'BetterParty_MenuSnow',
                'BetterParty_Reconnect',
                'BetterParty_Alerts', 'BetterParty_AutoSend',
                'BetterParty_AutoGreet'},
            '_BACKUP_LIST_LIMITS': {
                'BetterParty_SavedMsgs': 50,
                'BetterParty_Quick': 200,
                'BetterParty_Cmds': 200},
            '_BACKUP_STRING_KEYS': {
                'BetterParty_Theme', 'BetterParty_HubTab',
                'BetterParty_HubSort', 'BetterParty_TransLang',
                'BetterParty_Lang', 'BetterParty_Texture',
                'BetterParty_TextureName', 'BetterParty_TransSrcO',
                'BetterParty_TransTgtO', 'BetterParty_TransSrcY',
                'BetterParty_TransTgtY'},
            '_SPEED_VALUES': [0.5, 1.0, 1.8],
            '_HUB_SORTS': ['recent', 'name', 'joins', 'ping'],
            '_LANG_IN': {'en': {}, 'ar': {}, 'es': {}, 'fr': {}},
            '_TRANS_LANGS': {'Auto Detect': 'auto', 'English': 'en'},
            '_TEX_NAMES': ['Sky'],
            'THEMES': {'Aurora': {}, 'Winter': {}},
            '_normalize_theme_name': (
                lambda theme: 'Winter' if theme == 'Holiday' else theme),
            '_save_theme_preference': lambda theme: saved_themes.append(theme),
        }
        saved_themes = []
        namespace['_saved_themes'] = saved_themes
        _load_nodes(
            namespace,
            {'_srv_key', '_validate_settings_backup',
             '_settings_backup_json', '_parse_settings_backup',
             '_apply_settings_backup'})
        return namespace

    def test_disconnect_hook_survives_module_reload(self):
        class FakeScene:
            def __init__(self):
                self.disconnect_calls = 0

            def disconnect_from_host(self):
                self.disconnect_calls += 1

        scene = FakeScene()
        namespace = {
            '_tracker_timer': None,
            '_L': types.SimpleNamespace(user_left=False, reconnect_at=None),
            'bs': scene,
            'threading': types.SimpleNamespace(Thread=_FakeThread),
            'babase': types.SimpleNamespace(
                AppTimer=lambda *args, **kwargs: object()),
            '_tracker_tick': lambda: None,
            '_ping_monitor': lambda: None,
        }

        _load_nodes(namespace, {'_install_hooks'}, include_disconnect_state=True)
        namespace['_install_hooks']()
        installed_wrapper = scene.disconnect_from_host
        scene.disconnect_from_host()

        namespace['_L'] = types.SimpleNamespace(
            user_left=False, reconnect_at=None)
        _load_nodes(namespace, {'_install_hooks'},
                    include_disconnect_state=True)
        namespace['_install_hooks']()
        scene.disconnect_from_host()

        self.assertIs(scene.disconnect_from_host, installed_wrapper)
        self.assertEqual(scene.disconnect_calls, 2)
        self.assertTrue(namespace['_L'].user_left)

    def test_history_updates_name_without_counting_a_new_join(self):
        config = _FakeConfig()
        namespace = {
            '_CFG_HISTORY': 'BetterParty_ServerHistory',
            'babase': types.SimpleNamespace(
                app=types.SimpleNamespace(config=config)),
            'time': time,
            '_print_exception': lambda *_args, **_kwargs: None,
        }
        _load_nodes(namespace, {'_srv_key', '_hist', 'history_record'})

        record = namespace['history_record']
        first = record(' 127.0.0.1 ', 4321, 'Original name')
        updated = record('127.0.0.1', 4321, 'Updated name', joined=False)

        self.assertIs(first, updated)
        self.assertEqual(updated['count'], 1)
        self.assertEqual(updated['name'], 'Updated name')
        self.assertEqual(config.commit_count, 2)

    def test_backup_excludes_credentials_and_restores_only_epw_favorites(self):
        config = _FakeConfig()
        config['BetterParty_Theme'] = 'Aurora'
        config['BetterParty_MenuSnow'] = True
        config['BetterParty_SavedMsgs'] = ['Keep this private']
        config['BetterParty_MutedPlayers'] = [
            {'account': 'account-123', 'name': 'Alice'}]
        config['BetterParty_FriendsAuth2'] = 'do-not-export'
        config['Saved Servers'] = {
            'old.example@4321': {
                'addr': 'old.example', 'port': 4321, 'name': 'Old EPW fav'},
            'Game server': {
                'addr': 'game.example', 'port': 8765, 'name': 'Game server'},
            'new.example@5432': {
                'addr': 'new.example', 'port': 5432, 'name': 'New EPW fav'},
        }
        namespace = self._backup_namespace(config)

        payload = namespace['_settings_backup_json']()
        data = json.loads(payload)
        self.assertNotIn('BetterParty_FriendsAuth2', data['settings'])
        self.assertIs(data['settings']['BetterParty_MenuSnow'], True)
        self.assertEqual(
            data['settings']['BetterParty_MutedPlayers'],
            [{'account': 'account-123', 'name': 'Alice'}])
        self.assertEqual(
            data['favorites'],
            [
                {'addr': 'old.example', 'port': 4321, 'name': 'Old EPW fav'},
                {'addr': 'new.example', 'port': 5432, 'name': 'New EPW fav'},
            ])

        data['favorites'] = [
            {'addr': 'new.example', 'port': 5432, 'name': 'New EPW fav'}]
        data['settings']['BetterParty_Theme'] = 'Holiday'
        data['settings']['BetterParty_HolidayMenu'] = False
        payload = json.dumps(data)
        settings, favorites = namespace['_parse_settings_backup'](payload)
        namespace['_apply_settings_backup'](settings, favorites)
        saved = config['Saved Servers']
        self.assertIn('Game server', saved)
        self.assertNotIn('old.example@4321', saved)
        self.assertEqual(saved['new.example@5432']['name'], 'New EPW fav')
        self.assertEqual(config['BetterParty_FriendsAuth2'], 'do-not-export')
        self.assertEqual(config.commit_count, 1)
        self.assertEqual(namespace['_saved_themes'], ['Winter'])
        self.assertEqual(config['BetterParty_Theme'], 'Winter')
        self.assertIs(config['BetterParty_WinterMenu'], False)
        self.assertIs(config['BetterParty_MenuSnow'], True)
        self.assertEqual(
            config['BetterParty_MutedPlayers'],
            [{'account': 'account-123', 'name': 'Alice'}])

    def test_backup_rejects_unknown_settings_and_invalid_types(self):
        config = _FakeConfig()
        namespace = self._backup_namespace(config)
        parse_backup = namespace['_parse_settings_backup']
        payload = {
            'format': 'epw-settings',
            'version': 1,
            'settings': {'BetterParty_Theme': 'Aurora'},
            'favorites': [],
        }

        unsafe = dict(payload)
        unsafe['settings'] = {
            'BetterParty_FriendsAuth2': 'secret'}
        with self.assertRaises(ValueError):
            parse_backup(json.dumps(unsafe))

        invalid = dict(payload)
        invalid['settings'] = {'BetterParty_Auto': 'yes'}
        with self.assertRaises(ValueError):
            parse_backup(json.dumps(invalid))

        invalid_menu = dict(payload)
        invalid_menu['settings'] = {'BetterParty_HolidayMenu': 'yes'}
        with self.assertRaises(ValueError):
            parse_backup(json.dumps(invalid_menu))

        invalid_mutes = dict(payload)
        invalid_mutes['settings'] = {
            'BetterParty_MutedPlayers': [
                {'account': '', 'name': 'Alice'}]}
        with self.assertRaises(ValueError):
            parse_backup(json.dumps(invalid_mutes))

    def test_chat_search_filters_by_message_and_player(self):
        namespace = {}
        _load_nodes(namespace, {
            '_chat_message_sender', '_saved_message_sender',
            '_chat_player_names', '_search_chat_entries',
            '_is_local_mute_match'})

        matches = namespace['_search_chat_entries'](
            ['Bob: hello from recent', 'Alice: hello too'],
            ['Bob • hello saved at 2025/01/01:12:00'],
            ' HELLO ', 'bOb')

        self.assertEqual(
            matches,
            [
                ('recent', 'Bob: hello from recent', 'Bob'),
                ('saved', 'Bob • hello saved at 2025/01/01:12:00', 'Bob'),
            ])
        self.assertEqual(
            namespace['_chat_player_names'](
                ['Bob: hello', 'Alice: hi'],
                ['Charlie • saved at 2025/01/01:12:00'],
                ['Bob', 'Dana']),
            ['Alice', 'Bob', 'Charlie', 'Dana'])
        self.assertEqual(
            namespace['_search_chat_entries'](
                ['Bob: hello from recent'], [], '', 'bo'),
            [])
        is_muted = namespace['_is_local_mute_match']
        records = [
            {'account': 'account-123', 'name': 'Alice'},
            {'account': 'account-456', 'name': 'Bob'},
        ]
        self.assertTrue(is_muted('Alice', 'account-123', records))
        self.assertFalse(is_muted('Alice', 'account-789', records))
        self.assertTrue(is_muted('Bob', '', records))

    def test_chat_search_compact_layout_stacks_actions(self):
        namespace = {'textwrap': textwrap}
        _load_nodes(
            namespace,
            {'_chat_search_layout', '_chat_search_result_display'})

        actions, count, scroll = namespace['_chat_search_layout'](560, True)

        self.assertEqual(len(actions), 3)
        self.assertEqual({action[0] for action in actions}, {22})
        self.assertEqual({action[2] for action in actions}, {516})
        self.assertEqual(len({action[1] for action in actions}), 3)
        self.assertLessEqual(scroll[1] + scroll[3], count[1])
        self.assertLessEqual(count[1] + count[3], actions[2][1])
        self.assertEqual(
            {action[1] for action in
             namespace['_chat_search_layout'](560, False)[0]},
            {240})

        message = 'contract expires soon ' * 8
        display, height = namespace['_chat_search_result_display'](
            'SAVED', message)
        lines = display.splitlines()
        self.assertGreater(len(lines), 1)
        self.assertEqual(display.split(), f'[SAVED] {message}'.split())
        self.assertTrue(all(len(line) <= 68 for line in lines))
        self.assertEqual(height, max(34.0, 20.0 * len(lines)))

    def test_chat_search_fields_stay_fixed_above_results_scroll(self):
        search_class = next(
            node for node in SOURCE_TREE.body
            if isinstance(node, ast.ClassDef)
            and node.name == '_ChatSearchWindow')
        init = next(
            node for node in search_class.body
            if isinstance(node, ast.FunctionDef) and node.name == '__init__')
        assignments = {
            target.attr: node.value
            for node in ast.walk(init)
            if isinstance(node, ast.Assign)
            for target in node.targets
            if isinstance(target, ast.Attribute)
            and isinstance(target.value, ast.Name)
            and target.value.id == 'self'
        }

        def parent_for(attr):
            call = assignments[attr]
            return next(
                keyword.value.attr for keyword in call.keywords
                if keyword.arg == 'parent'
                and isinstance(keyword.value, ast.Attribute)
                and isinstance(keyword.value.value, ast.Name)
                and keyword.value.value.id == 'self')

        self.assertEqual(parent_for('_query'), '_root')
        self.assertEqual(parent_for('_scroll'), '_root')
        self.assertEqual(parent_for('_col'), '_scroll')

    def test_exceptions_are_logged_with_the_active_error(self):
        class CaptureLogger:
            message = None
            exception = None

            def exception(self, message):
                self.message = message
                self.exception = sys.exc_info()[1]

        logger = CaptureLogger()
        output = io.StringIO()
        namespace = {
            '_LOGGER': logger,
            '_ensure_error_file_handler': lambda: None,
            'sys': types.SimpleNamespace(stdout=output),
            'traceback': traceback,
        }
        _load_nodes(namespace, {'_print_exception'})

        try:
            raise RuntimeError('diagnostic test')
        except RuntimeError:
            namespace['_print_exception']('Updater: test failure')

        self.assertEqual(logger.message, 'Updater: test failure')
        self.assertIsInstance(logger.exception, RuntimeError)
        self.assertEqual(str(logger.exception), 'diagnostic test')
        self.assertIn('ERROR EPW: Updater: test failure', output.getvalue())
        self.assertIn('RuntimeError: diagnostic test', output.getvalue())

    def test_exceptions_write_a_rotating_file_in_user_mods_directory(self):
        with tempfile.TemporaryDirectory() as log_dir:
            logger = logging.getLogger('EPW-regression-file-log')
            old_handlers = list(logger.handlers)
            for handler in old_handlers:
                logger.removeHandler(handler)
                handler.close()
            namespace = {
                '__version__': 'v3.44',
                '_LOGGER': logger,
                'babase': types.SimpleNamespace(
                    app=types.SimpleNamespace(
                        env=types.SimpleNamespace(
                            python_directory_user=log_dir))),
                'logging': logging,
                'os': os,
                'RotatingFileHandler': RotatingFileHandler,
                'sys': types.SimpleNamespace(stdout=io.StringIO()),
                'time': time,
                'traceback': traceback,
            }
            _load_nodes(namespace, {
                '_ensure_error_file_handler', '_print_exception'})

            try:
                namespace['_ensure_error_file_handler']()
                try:
                    logger.warning('BetterParty: close button activated')
                    raise RuntimeError('file diagnostic test')
                except RuntimeError:
                    namespace['_print_exception']('EPW file test')

                log_path = pathlib.Path(
                    log_dir, 'Enhanced_PartyWindow.log')
                content = log_path.read_text(encoding='utf-8')
                self.assertIn('EPW file test', content)
                self.assertIn(
                    'BetterParty: close button activated', content)
                self.assertIn('RuntimeError: file diagnostic test', content)
                self.assertIn('EPW: v3.44 diagnostics active', content)
                self.assertIn(
                    'EPW: v3.44 diagnostics active',
                    namespace['sys'].stdout.getvalue())
                self.assertEqual(
                    next(iter(logger.handlers)).level, logging.WARNING)
            finally:
                for handler in list(logger.handlers):
                    logger.removeHandler(handler)
                    handler.close()
                for handler in old_handlers:
                    logger.addHandler(handler)

    def test_hot_reload_upgrades_existing_epw_log_handler(self):
        with tempfile.TemporaryDirectory() as log_dir:
            logger = logging.getLogger('EPW-regression-hot-reload')
            old_handlers = list(logger.handlers)
            for handler in old_handlers:
                logger.removeHandler(handler)
                handler.close()
            old_level = logger.level
            try:
                handler = RotatingFileHandler(
                    pathlib.Path(log_dir, 'Enhanced_PartyWindow.log'),
                    maxBytes=512 * 1024, backupCount=2, encoding='utf-8')
                handler.setLevel(logging.ERROR)
                handler._epw_error_file = True
                logger.addHandler(handler)
                logger.setLevel(logging.WARNING)
                namespace = {
                    '_LOGGER': logger,
                    'logging': logging,
                }
                _load_nodes(namespace, {'_ensure_error_file_handler'})

                namespace['_ensure_error_file_handler']()
                logger.warning('BetterParty: close button activated')
                handler.flush()

                self.assertEqual(handler.level, logging.WARNING)
                content = pathlib.Path(
                    log_dir, 'Enhanced_PartyWindow.log').read_text(
                        encoding='utf-8')
                self.assertIn(
                    'BetterParty: close button activated', content)
                self.assertEqual(len(logger.handlers), 1)
            finally:
                logger.removeHandler(handler)
                handler.close()
                logger.setLevel(old_level)
                for existing in old_handlers:
                    logger.addHandler(existing)

    def test_plugin_diagnostics_use_no_bracketed_direct_prints(self):
        trees = (SOURCE_TREE, ast.parse(_friends_source()))
        direct_prints = [
            node for tree in trees for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == 'print']

        self.assertEqual(direct_prints, [])

    def test_custom_popup_disables_the_native_backing(self):
        popup_class = next(
            node for node in SOURCE_TREE.body
            if isinstance(node, ast.ClassDef)
            and node.name == '_EPWPopupMenuWindow')
        init = next(
            node for node in popup_class.body
            if isinstance(node, ast.FunctionDef) and node.name == '__init__')
        disables_background = any(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == 'containerwidget'
            and any(keyword.arg == 'edit'
                    and isinstance(keyword.value, ast.Attribute)
                    and keyword.value.attr == 'root_widget'
                    for keyword in node.keywords)
            and any(keyword.arg == 'background'
                    and isinstance(keyword.value, ast.Constant)
                    and keyword.value.value is False
                    for keyword in node.keywords)
            for node in ast.walk(init))

        self.assertTrue(disables_background)

    def test_epw_windows_do_not_close_on_outside_click(self):
        outside_click_calls = [
            keyword.value
            for node in ast.walk(SOURCE_TREE)
            if isinstance(node, ast.Call)
            for keyword in node.keywords
            if keyword.arg == 'on_outside_click_call']

        self.assertTrue(outside_click_calls)
        self.assertTrue(all(
            isinstance(value, ast.Constant) and value.value is None
            for value in outside_click_calls))

    def test_local_mutes_persist_and_update_by_account_id(self):
        config = _FakeConfig()
        namespace = {
            'babase': types.SimpleNamespace(
                app=types.SimpleNamespace(config=config)),
            '_CFG_MUTED_PLAYERS': 'BetterParty_MutedPlayers',
            '_MAX_MUTED_PLAYERS': 200,
        }
        _load_nodes(namespace, {
            '_local_muted_players', '_set_local_player_muted'})
        set_muted = namespace['_set_local_player_muted']

        set_muted('account-123', 'Alice', True)
        set_muted('account-123', 'Alice updated', True)
        self.assertEqual(
            config['BetterParty_MutedPlayers'],
            [{'account': 'account-123', 'name': 'Alice updated'}])
        set_muted('account-123', 'Alice updated', False)
        self.assertEqual(config['BetterParty_MutedPlayers'], [])
        self.assertEqual(config.commit_count, 3)

    def test_friends_notice_wraps_to_roster_width(self):
        rendered = {}
        wrapped = {}

        def wrap(text, max_pixels, scale):
            wrapped.update(text=text, max_pixels=max_pixels, scale=scale)
            return ['A notice', 'that wraps']

        namespace = {
            'bui': types.SimpleNamespace(
                textwidget=lambda **kwargs: rendered.update(kwargs)),
            '_fr_wrap': wrap,
        }
        _load_nodes(namespace, {'_fr_set_notice'})
        party = types.SimpleNamespace(ROSTER_W=232, _empty_ros='empty')

        namespace['_fr_set_notice'](party, 'A notice that wraps')

        self.assertEqual(rendered['maxwidth'], 200.0)
        self.assertEqual(rendered['text'], 'A notice\nthat wraps')
        self.assertEqual(wrapped['max_pixels'], 120.0)
        self.assertEqual(rendered['edit'], 'empty')

    def test_friends_add_buttons_fit_inside_their_row_slots(self):
        friends_source = _friends_source()
        start = friends_source.index('def _fr_render_players(party) -> str:')
        end = friends_source.index('\n\n_FR_CARD_H', start)
        player_renderer = friends_source[start:end]

        self.assertEqual(
            player_renderer.count(
                "position=(cw - 26, 1), size=(22, 22), label=''"), 2)
        self.assertEqual(player_renderer.count('iconscale=0.55'), 2)

    def test_player_list_add_button_dispatches_friend_request(self):
        friends_source = _friends_source()
        start = friends_source.index('def _fr_render_players(party) -> str:')
        end = friends_source.index('\n\n_FR_CARD_H', start)
        renderer = ast.parse(friends_source[start:end]).body[0]
        button_calls = []
        requests = []
        namespace = {
            'bui': types.SimpleNamespace(
                containerwidget=lambda **kwargs: object(),
                textwidget=lambda **kwargs: object(),
                buttonwidget=lambda **kwargs: (
                    button_calls.append(kwargs) or object()),
                gettexture=lambda name: name,
                Lstr=lambda **kwargs: kwargs.get('value', '')),
            '_FR': types.SimpleNamespace(friend_keys=set(), sent=set()),
            '_fr_norm': lambda value: str(value).strip().casefold(),
            '_fr_clean': lambda value: str(value or '').strip(),
            '_fr_my_name': lambda: 'Owner',
            '_fr_get_nick': lambda account: '',
            '_fr_text': lambda *args, **kwargs: None,
            '_fr_fit': lambda value, *args: value,
            '_weak_method_call': lambda *args: (lambda: None),
            '_weak_call_args': lambda func, owner, *args: (
                lambda: func(owner, *args)),
            '_fr_add_friend': lambda *args: requests.append(args),
        }
        module = ast.Module(
            body=[FUTURE_ANNOTATIONS, renderer], type_ignores=[])
        ast.fix_missing_locations(module)
        exec(compile(module, '<friends renderer>', 'exec'), namespace)
        entry = {
            'display_string': 'TargetAccount',
            'client_id': 3,
            'players': [{'name_full': 'Panda', 'name': 'Panda'}],
        }
        party = types.SimpleNamespace(
            _roster=[entry],
            _skin=types.SimpleNamespace(pal={'accent': (1.0, 0.5, 0.2)}),
            ROSTER_W=232,
            _my_name='Owner',
            _rcol=object(),
            _roster_widgets=[],
            _fr_cards=[],
            _roster_name=lambda roster_entry: 'Panda')

        namespace['_fr_render_players'](party)

        self.assertEqual(len(button_calls), 1)
        self.assertEqual(button_calls[0]['size'], (22, 22))
        button_calls[0]['on_activate_call']()
        self.assertEqual(
            requests, [(party, 'TargetAccount', 'Panda', False)])

    def test_friends_polling_skips_closing_or_deleted_party_widgets(self):
        friends_tree = ast.parse(_friends_source())
        names = {'_fr_party_alive', '_fr_render', '_fr_party_tick'}
        nodes = [
            node for node in friends_tree.body
            if isinstance(node, ast.FunctionDef) and node.name in names]
        namespace = {
            '_FR': types.SimpleNamespace(party=None),
            '_fr_sig': lambda _party: self.fail(
                'renderer read state for a dead window'),
            '_print_exception': lambda _message: self.fail(
                'dead window should not enter renderer'),
        }
        module = ast.Module(
            body=[FUTURE_ANNOTATIONS, *nodes], type_ignores=[])
        ast.fix_missing_locations(module)
        exec(compile(module, '<friends lifecycle>', 'exec'), namespace)

        class FakeWidget:
            def __init__(self, exists):
                self._exists = exists

            def exists(self):
                return self._exists

        parties = [
            types.SimpleNamespace(_closing=True),
            types.SimpleNamespace(
                _closing=False,
                _root_widget=FakeWidget(False),
                _rcol=FakeWidget(True)),
        ]
        for party in parties:
            namespace['_fr_render'](party)
            namespace['_fr_party_tick'](party)

    def test_friend_request_cancel_waits_for_server_and_reports_failure(self):
        requests = []
        logs = []
        alerts = []
        refreshes = []
        completions = []
        sounds = []
        ui_refreshes = []

        class CaptureLogger:
            def error(self, *args):
                logs.append(args)

        state = types.SimpleNamespace(
            sent={'friend-key'},
            requests=[{'key': 'friend-key'}],
            rpc=lambda op, data, callback: (
                requests.append((op, data, callback))),
            refresh_friends=lambda: refreshes.append(True))
        namespace = {
            '_FR': state,
            '_LOGGER': CaptureLogger(),
            '_fr_alert': lambda *args: alerts.append(args),
            '_fr_err_text': lambda _res: 'The request could not be canceled.',
            '_fr_refresh_ui': lambda: ui_refreshes.append(True),
            'bui': types.SimpleNamespace(
                getsound=lambda _name: types.SimpleNamespace(
                    play=lambda: sounds.append(True))),
        }
        _load_friend_nodes(namespace, {'_fr_decline'})

        namespace['_fr_decline'](
            'friend-key', completions.append)

        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0][0:2], (
            'dec', {'friend': 'friend-key'}))
        self.assertEqual(state.sent, {'friend-key'})
        requests[0][2]({
            'status': 503, 'http': 503, 'err': None, 'data': {}})

        self.assertEqual(state.sent, {'friend-key'})
        self.assertEqual(completions, [False])
        self.assertEqual(len(logs), 1)
        self.assertIn('Friends request %s failed', logs[0][0])
        self.assertEqual(logs[0][1], 'cancel')
        self.assertIn('503', str(logs[0]))
        self.assertEqual(alerts[0][0], 'Could not cancel friend request')
        self.assertEqual(refreshes, [True])
        self.assertEqual(state.requests, [{'key': 'friend-key'}])

        namespace['_fr_decline'](
            'friend-key', completions.append)
        requests[1][2]({
            'status': 200, 'http': None, 'err': None, 'data': {}})
        self.assertEqual(state.sent, set())
        self.assertEqual(state.requests, [])
        self.assertEqual(completions, [False, True])
        self.assertEqual(refreshes, [True, True])
        self.assertEqual(sounds, [True])
        self.assertEqual(ui_refreshes, [True])

    def test_friend_profile_cancel_updates_only_after_server_success(self):
        callbacks = []
        footer_refreshes = []

        class FakeProfile:
            _key = 'friend-key'
            _rel = 'sent'
            _root = types.SimpleNamespace(exists=lambda: True)

            def _footer(self):
                footer_refreshes.append(True)

        profile = FakeProfile()
        namespace = {
            '_fr_decline': lambda key, callback: (
                callbacks.append((key, callback))),
            'weakref': weakref,
        }
        _load_friend_method(namespace, '_FrProfile', '_decline')

        namespace['_decline'](profile)

        self.assertEqual(profile._rel, 'sent')
        self.assertEqual(footer_refreshes, [])
        self.assertEqual(callbacks[0][0], 'friend-key')
        callbacks[0][1](False)
        self.assertEqual(profile._rel, 'sent')
        callbacks[0][1](True)
        self.assertEqual(profile._rel, 'none')
        self.assertEqual(footer_refreshes, [True])

        orphan = FakeProfile()
        namespace['_decline'](orphan)
        orphan_callback = callbacks[1][1]
        orphan_ref = weakref.ref(orphan)
        del orphan
        gc.collect()
        self.assertIsNone(orphan_ref())
        orphan_callback(True)
        self.assertEqual(footer_refreshes, [True])

    def test_inbox_deny_keeps_item_open_until_decline_succeeds(self):
        requests = []
        finishes = []
        reads = []
        closes = []

        class FakeInboxAlert:
            _peer = 'incoming-friend'

            def _finish(self):
                finishes.append(True)

        class FakeInboxWindow:
            def _read(self, item):
                reads.append(item)

            def close(self):
                closes.append(True)

        alert_namespace = {
            '_fr_decline': lambda peer, callback: (
                requests.append(('alert', peer, callback))),
            'weakref': weakref,
        }
        _load_friend_method(
            alert_namespace, '_FrInboxAlert', '_deny')
        alert = FakeInboxAlert()
        alert_namespace['_deny'](alert)
        self.assertEqual(finishes, [])
        self.assertEqual(requests[0][0:2], ('alert', 'incoming-friend'))
        requests[0][2](False)
        self.assertEqual(finishes, [])
        requests[0][2](True)
        self.assertEqual(finishes, [True])

        window_namespace = {
            '_fr_decline': lambda peer, callback: (
                requests.append(('window', peer, callback))),
            'weakref': weakref,
        }
        _load_friend_method(window_namespace, '_FrInboxWindow', '_deny')
        window = FakeInboxWindow()
        item = {'p': 'another-friend'}
        window_namespace['_deny'](window, item)
        self.assertEqual(reads, [])
        self.assertEqual(closes, [])
        self.assertEqual(requests[1][0:2], ('window', 'another-friend'))
        requests[1][2](False)
        self.assertEqual(reads, [])
        self.assertEqual(closes, [])
        requests[1][2](True)
        self.assertEqual(reads, [item])
        self.assertEqual(closes, [True])

    def test_menu_snow_option_toggles_and_persists(self):
        config = _FakeConfig()
        config['BetterParty_MenuSnow'] = True
        config.resolve = lambda _key: False
        refreshes = []
        messages = []
        namespace = {
            'babase': types.SimpleNamespace(
                app=types.SimpleNamespace(config=config)),
            '_CFG_MENU_SNOW': 'BetterParty_MenuSnow',
            '_CFG_AUTO_SEND': 'BetterParty_AutoSend',
            '_CFG_RECONNECT': 'BetterParty_Reconnect',
            '_CFG_ALERTS': 'BetterParty_Alerts',
            '_CFG_TRANS_TGT_O': 'BetterParty_TransTgtO',
            '_CFG_TRANS_TGT_Y': 'BetterParty_TransTgtY',
            '_T': lambda key, **kwargs: (
                f"{key}: {kwargs['s']}" if 's' in kwargs else key),
            '_onoff': lambda value: 'On' if value else 'Off',
            '_fr_auto_greet_enabled': lambda: True,
            '_epw_menu_snow_update': lambda _party=None: refreshes.append(True),
            'bui': types.SimpleNamespace(
                screenmessage=lambda *args, **kwargs: (
                    messages.append((args, kwargs)))),
        }
        _load_nodes(namespace, {'_options_items', '_options_choice'})

        choices, labels = namespace['_options_items']()
        snow_index = choices.index('menu_snow')
        self.assertEqual(labels[snow_index], 'menu_snow: On')

        namespace['_options_choice']('menu_snow')
        self.assertIs(config['BetterParty_MenuSnow'], False)
        self.assertEqual(config.commit_count, 1)
        self.assertEqual(len(refreshes), 1)
        self.assertEqual(messages[-1][0][0], 'menu_snow: Off')

        namespace['_options_choice']('menu_snow')
        self.assertIs(config['BetterParty_MenuSnow'], True)
        self.assertEqual(config.commit_count, 2)
        self.assertEqual(len(refreshes), 2)

    def test_menu_snow_animates_and_cleans_up_when_disabled(self):
        class FakeWidget:
            def __init__(self, params=None):
                self.deleted = False
                self.edits = []
                self.params = params or {}

            def exists(self):
                return not self.deleted

            def delete(self):
                self.deleted = True

        class FakeMenu:
            pass

        config = {'BetterParty_MenuSnow': True}
        particles = []
        timers = []

        def imagewidget(**kwargs):
            if 'edit' in kwargs:
                kwargs['edit'].edits.append(kwargs)
                return kwargs['edit']
            particle = FakeWidget(kwargs)
            particles.append(particle)
            return particle

        class FakeTimer:
            def __init__(self, _delay, callback, repeat):
                self.callback = callback
                self.repeat = repeat
                timers.append(self)

        menu = FakeMenu()
        menu._root_widget = FakeWidget()
        menu._width = 100
        menu._height = 60
        namespace = {
            '_MAIN_MENU_REF': None,
            '_CFG_MENU_SNOW': 'BetterParty_MenuSnow',
            '_print_exception': lambda message: self.fail(message),
            'babase': types.SimpleNamespace(
                app=types.SimpleNamespace(config=config)),
            'bui': types.SimpleNamespace(
                gettexture=lambda _name: object(),
                imagewidget=imagewidget,
                AppTimer=FakeTimer),
            'math': math,
            'random': random,
            'weakref': weakref,
        }
        _load_nodes(namespace, {'_epw_snow_clear', '_epw_snow_start'})

        namespace['_epw_snow_start'](menu, main_menu=True)

        self.assertEqual(len(particles), 32)
        self.assertTrue(all(particle.params['size'][0] >= 3.5
                            for particle in particles))
        self.assertTrue(all(particle.params['opacity'] >= 0.55
                            for particle in particles))
        self.assertTrue(all(flake['speed'] >= 1.0
                            for flake in menu._epw_snowflakes))
        self.assertTrue(timers[0].repeat)
        self.assertIsNotNone(menu._epw_snow_timer)
        timers[0].callback()
        self.assertTrue(all(particle.edits for particle in particles))

        config['BetterParty_MenuSnow'] = False
        timers[0].callback()
        self.assertTrue(all(particle.deleted for particle in particles))
        self.assertEqual(menu._epw_snowflakes, [])
        self.assertIsNone(menu._epw_snow_timer)

        config['BetterParty_MenuSnow'] = True
        party = FakeMenu()
        party._root_widget = FakeWidget()
        party._W = 662
        party._H = 520
        namespace['_epw_snow_start'](party)
        party_particles = particles[32:]

        self.assertEqual(len(party_particles), 64)
        self.assertTrue(all(particle.params['size'][0] >= 3.0
                            for particle in party_particles))
        self.assertTrue(all(0.28 <= particle.params['opacity'] <= 0.48
                            for particle in party_particles))
        self.assertTrue(all(flake['speed'] >= 1.4
                            for flake in party._epw_snowflakes))
        self.assertIs(namespace['_MAIN_MENU_REF'](), menu)
        self.assertTrue(timers[1].repeat)
        timers[1].callback()
        self.assertTrue(all(particle.edits for particle in party_particles))

        config['BetterParty_MenuSnow'] = False
        timers[1].callback()
        self.assertTrue(all(particle.deleted for particle in party_particles))
        self.assertEqual(party._epw_snowflakes, [])
        self.assertIsNone(party._epw_snow_timer)

    def test_winter_theme_is_selectable_and_styles_chat(self):
        theme_node = next(
            node for node in SOURCE_TREE.body
            if isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == 'THEMES')
        order_node = next(
            node for node in SOURCE_TREE.body
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name)
                    and target.id == 'THEME_ORDER' for target in node.targets))
        module = ast.Module(
            body=[FUTURE_ANNOTATIONS, theme_node, order_node],
            type_ignores=[])
        ast.fix_missing_locations(module)
        theme_namespace = {}
        exec(compile(module, str(SOURCE_PATH), 'exec'), theme_namespace)
        self.assertIn('Winter', theme_namespace['THEME_ORDER'])
        self.assertGreater(
            theme_namespace['THEMES']['Winter']['a'][2],
            theme_namespace['THEMES']['Winter']['a'][0])
        self.assertGreater(
            theme_namespace['THEMES']['Winter']['b'][2],
            theme_namespace['THEMES']['Winter']['b'][0])

        namespace = {}
        _load_method(namespace, 'BetterPartyWindow', '_msg_color')
        _load_method(namespace, 'BetterPartyWindow', '_display_chat_message')
        window = types.SimpleNamespace(
            _theme_name='Winter', _my_name='Nizar')
        self.assertTrue(
            namespace['_display_chat_message'](
                window, 'Nizar: hello').startswith('❄ '))
        self.assertTrue(
            namespace['_display_chat_message'](
                window, 'Guest: hi Nizar').startswith('❅ '))
        self.assertTrue(
            namespace['_display_chat_message'](
                window, 'Guest: hello', index=0).startswith('❄ '))
        self.assertTrue(
            namespace['_display_chat_message'](
                window, 'Guest: hello', index=1).startswith('❅ '))
        self.assertNotEqual(
            namespace['_msg_color'](window, 'A: hello'),
            namespace['_msg_color'](window, 'B: hello'))
        window._theme_name = 'Aurora'
        self.assertEqual(
            namespace['_display_chat_message'](
                window, 'Guest: hello'), 'Guest: hello')

    def test_theme_preference_round_trips_and_switches_after_restart(self):
        with tempfile.TemporaryDirectory() as theme_dir:
            config = _FakeConfig()
            config['BetterParty_Theme'] = 'Aurora'
            diagnostics = []
            namespace = {
                'babase': types.SimpleNamespace(app=types.SimpleNamespace(
                    config=config,
                    env=types.SimpleNamespace(
                        python_directory_user=theme_dir))),
                'os': os,
                'json': json,
                'tempfile': tempfile,
                '__file__': str(pathlib.Path(theme_dir) / 'mod.py'),
                '_CFG_THEME': 'BetterParty_Theme',
                '_THEME_PREF_FORMAT': 'epw-theme-preference',
                '_THEME_PREF_VERSION': 1,
                '_THEME_PREF_FILENAME': 'Enhanced_PartyWindow.theme.json',
                'THEMES': {'Aurora': {}, 'Winter': {}, 'Frost': {}},
                '_normalize_theme_name': (
                    lambda theme: 'Winter' if theme == 'Holiday' else theme),
                '_winter_diagnostic': diagnostics.append,
                '_print_exception': lambda message: self.fail(message),
                '_CFG_WINTER_MENU': 'BetterParty_WinterMenu',
                '_CFG_LEGACY_HOLIDAY_MENU': 'BetterParty_HolidayMenu',
            }
            _load_nodes(namespace, {
                '_theme_preference_path', '_valid_theme_preference',
                '_save_theme_preference', '_restore_theme_preference'})

            save_theme = namespace['_save_theme_preference']
            restore_theme = namespace['_restore_theme_preference']
            self.assertTrue(save_theme('Winter'))

            # Simulate a fresh app config that lost the selected value.
            config['BetterParty_Theme'] = 'Aurora'
            self.assertEqual(restore_theme(), 'Winter')
            self.assertEqual(config['BetterParty_Theme'], 'Winter')
            self.assertEqual(config.commit_count, 1)
            self.assertTrue(any(
                'active theme: Winter' in message
                and 'EPW preference file' in message
                for message in diagnostics))

            self.assertTrue(save_theme('Frost'))
            config['BetterParty_Theme'] = 'Winter'
            self.assertEqual(restore_theme(), 'Frost')
            self.assertEqual(config['BetterParty_Theme'], 'Frost')

            pref_path = namespace['_theme_preference_path']()
            self.assertEqual(
                json.loads(pathlib.Path(pref_path).read_text(encoding='utf-8')),
                {'format': 'epw-theme-preference', 'version': 1,
                 'theme': 'Frost'})
            with self.assertRaises(ValueError):
                save_theme('not-a-theme')

    def test_winter_main_menu_defaults_on_independent_of_color_theme(self):
        config = {'BetterParty_Theme': 'Midnight'}
        namespace = {
            'babase': types.SimpleNamespace(
                app=types.SimpleNamespace(config=config)),
            '_CFG_WINTER_MENU': 'BetterParty_WinterMenu',
            '_CFG_LEGACY_HOLIDAY_MENU': 'BetterParty_HolidayMenu',
        }
        _load_nodes(namespace, {'_winter_menu_enabled'})
        self.assertTrue(namespace['_winter_menu_enabled']())
        config['BetterParty_WinterMenu'] = False
        self.assertFalse(namespace['_winter_menu_enabled']())

    def test_theme_preference_seeds_and_recovers_from_invalid_file(self):
        with tempfile.TemporaryDirectory() as theme_dir:
            config = _FakeConfig()
            config['BetterParty_Theme'] = 'Winter'
            diagnostics = []
            namespace = {
                'babase': types.SimpleNamespace(app=types.SimpleNamespace(
                    config=config,
                    env=types.SimpleNamespace(
                        python_directory_user=theme_dir))),
                'os': os,
                'json': json,
                'tempfile': tempfile,
                '__file__': str(pathlib.Path(theme_dir) / 'mod.py'),
                '_CFG_THEME': 'BetterParty_Theme',
                '_THEME_PREF_FORMAT': 'epw-theme-preference',
                '_THEME_PREF_VERSION': 1,
                '_THEME_PREF_FILENAME': 'Enhanced_PartyWindow.theme.json',
                'THEMES': {'Aurora': {}, 'Winter': {}},
                '_normalize_theme_name': (
                    lambda theme: 'Winter' if theme == 'Holiday' else theme),
                '_winter_diagnostic': diagnostics.append,
                '_print_exception': lambda message: self.fail(message),
                '_CFG_WINTER_MENU': 'BetterParty_WinterMenu',
                '_CFG_LEGACY_HOLIDAY_MENU': 'BetterParty_HolidayMenu',
            }
            _load_nodes(namespace, {
                '_theme_preference_path', '_valid_theme_preference',
                '_save_theme_preference', '_restore_theme_preference'})

            restore_theme = namespace['_restore_theme_preference']
            pref_path = pathlib.Path(namespace['_theme_preference_path']())
            self.assertEqual(restore_theme(), 'Winter')
            self.assertTrue(pref_path.exists())

            pref_path.write_text('{bad json', encoding='utf-8')
            config['BetterParty_Theme'] = 'Aurora'
            self.assertEqual(restore_theme(), 'Aurora')
            payload = json.loads(pref_path.read_text(encoding='utf-8'))
            self.assertEqual(payload['theme'], 'Aurora')
            self.assertTrue(any(
                'invalid saved theme preference' in message
                for message in diagnostics))

    def test_legacy_theme_and_menu_setting_migrate_to_winter(self):
        with tempfile.TemporaryDirectory() as theme_dir:
            config = _FakeConfig()
            config['BetterParty_Theme'] = 'Holiday'
            config['BetterParty_HolidayMenu'] = False
            diagnostics = []
            namespace = {
                'babase': types.SimpleNamespace(app=types.SimpleNamespace(
                    config=config,
                    env=types.SimpleNamespace(
                        python_directory_user=theme_dir))),
                'os': os,
                'json': json,
                'tempfile': tempfile,
                '__file__': str(pathlib.Path(theme_dir) / 'mod.py'),
                '_CFG_THEME': 'BetterParty_Theme',
                '_CFG_WINTER_MENU': 'BetterParty_WinterMenu',
                '_CFG_LEGACY_HOLIDAY_MENU': 'BetterParty_HolidayMenu',
                '_THEME_PREF_FORMAT': 'epw-theme-preference',
                '_THEME_PREF_VERSION': 1,
                '_THEME_PREF_FILENAME': 'Enhanced_PartyWindow.theme.json',
                'THEMES': {'Aurora': {}, 'Winter': {}},
                '_normalize_theme_name': (
                    lambda theme: 'Winter' if theme == 'Holiday' else theme),
                '_winter_diagnostic': diagnostics.append,
                '_print_exception': lambda message: self.fail(message),
            }
            _load_nodes(namespace, {
                '_theme_preference_path', '_valid_theme_preference',
                '_save_theme_preference', '_restore_theme_preference'})

            pref_path = pathlib.Path(namespace['_theme_preference_path']())
            pref_path.write_text(json.dumps({
                'format': 'epw-theme-preference',
                'version': 1,
                'theme': 'Holiday',
            }), encoding='utf-8')

            self.assertEqual(namespace['_restore_theme_preference'](), 'Winter')
            self.assertEqual(config['BetterParty_Theme'], 'Winter')
            self.assertIs(config['BetterParty_WinterMenu'], False)
            self.assertEqual(
                json.loads(pref_path.read_text(encoding='utf-8'))['theme'],
                'Winter')
            self.assertTrue(any(
                'preference file migrated' in message
                for message in diagnostics))

    def test_winter_hook_setup_restores_theme_and_stock_logo_before_map(self):
        calls = []
        namespace = {
            '_restore_theme_preference': lambda: calls.append('restore'),
            '_winter_menu_enabled': lambda: True,
            '_winter_diagnostic': lambda _message: None,
            '_restore_stock_menu_logo': lambda: calls.append('stock logo'),
            '_fr_install_winter_map_hook': lambda: calls.append('map'),
        }
        _load_nodes(namespace, {'_install_winter_hooks'})
        namespace['_install_winter_hooks']()
        namespace['_install_winter_hooks']()
        self.assertEqual(
            calls,
            ['restore', 'stock logo', 'map',
             'restore', 'stock logo', 'map'])

    def test_winter_upgrade_restores_stock_main_menu_logo(self):
        class FakeMainMenuActivity:
            def _stock_get_logo(self):
                return 'native-logo'

            def _old_epw_get_logo(self):
                return 'old-star-logo'

            def _stock_make_logo(self, *args, **kwargs):
                return None

            def _old_epw_make_logo(self, *args, **kwargs):
                return None

        FakeMainMenuActivity._get_custom_logo_tex = (
            FakeMainMenuActivity._old_epw_get_logo)
        FakeMainMenuActivity._make_logo = (
            FakeMainMenuActivity._old_epw_make_logo)
        FakeMainMenuActivity._epw_holiday_logo_original = (
            FakeMainMenuActivity._stock_get_logo)
        FakeMainMenuActivity._epw_holiday_logo_original_make_logo = (
            FakeMainMenuActivity._stock_make_logo)
        FakeMainMenuActivity._epw_holiday_logo_patch_version = 8

        menu_module = types.ModuleType('bascenev1lib.mainmenu')
        menu_module.MainMenuActivity = FakeMainMenuActivity
        root_module = types.ModuleType('bascenev1lib')
        root_module.__path__ = []
        diagnostics = []
        namespace = {
            'sys': sys,
            '_winter_diagnostic': diagnostics.append,
            '_print_exception': lambda message: self.fail(message),
        }
        _load_nodes(namespace, {'_restore_stock_menu_logo'})
        with mock.patch.dict(sys.modules, {
                'bascenev1lib': root_module,
                'bascenev1lib.mainmenu': menu_module}):
            namespace['_restore_stock_menu_logo']()

        self.assertIs(
            FakeMainMenuActivity._get_custom_logo_tex,
            FakeMainMenuActivity._stock_get_logo)
        self.assertIs(
            FakeMainMenuActivity._make_logo,
            FakeMainMenuActivity._stock_make_logo)
        self.assertFalse(hasattr(
            FakeMainMenuActivity, '_epw_holiday_logo_patch_version'))
        self.assertIn('stock main-menu logo restored', diagnostics)

    def test_winter_retextures_menu_pad(self):
        events = []
        diagnostics = []
        failures = []
        lake_asset_missing = {'value': False}
        preview_asset_missing = {'value': False}

        class FakeThePad:
            @classmethod
            def preload(cls):
                events.append('pad-preload')
                cls._preload_data = cls.on_preload()

            @classmethod
            def on_preload(cls):
                del cls
                events.append('pad-assets')
                return {
                    'mesh': 'pad-mesh', 'tex': 'wood-texture',
                    'bgmesh': 'menu-bgmesh', 'bgtex': 'menu-bgtex'}

            def __init__(self, main_menu_style=False):
                self.main_menu_style = main_menu_style
                self.preloaddata = type(self)._preload_data
                self.node = bs.newnode('terrain', attrs={
                    'mesh': self.preloaddata['mesh'],
                    'color_texture': self.preloaddata['tex']})
                self.background = bs.newnode('terrain', attrs={
                    'mesh': self.preloaddata['bgmesh'],
                    'color_texture': self.preloaddata['bgtex']})

        class FakeLakeFrigid:
            @classmethod
            def on_preload(cls):
                del cls
                events.append('lake-assets')
                if lake_asset_missing['value']:
                    raise RuntimeError('mobile Lake Frigid asset unavailable')
                return {
                    'tex': 'lake-frigid-texture',
                    'tex_reflections': 'lake-frigid-reflections',
                }

        maps_module = types.SimpleNamespace(
            ThePad=FakeThePad, LakeFrigid=FakeLakeFrigid)

        globalsnode = types.SimpleNamespace()
        created_nodes = []

        def newnode(node_type, *, attrs):
            node = types.SimpleNamespace(node_type=node_type, attrs=dict(attrs))
            created_nodes.append(node)
            return node

        bs = types.SimpleNamespace(newnode=newnode)

        class FakeMainMenuActivity:
            _epw_holiday_map_patch_version = 7  # Simulate the v3.67 hook.

            def __init__(self):
                self.globalsnode = globalsnode

            def on_transition_in(self):
                map_class = maps_module.ThePad
                map_class.preload()
                self.map = map_class(main_menu_style=True)

        FakeMainMenuActivity._epw_holiday_map_original = (
            FakeMainMenuActivity.on_transition_in)

        config = {
            'BetterParty_Theme': 'Midnight',
            'BetterParty_WinterMenu': True,
        }

        def get_preview_texture():
            if preview_asset_missing['value']:
                raise RuntimeError('mobile preview unavailable')
            return 'lake-frigid-preview'

        winter_texture_handle = types.SimpleNamespace(get=get_preview_texture)
        mainmenu_module = types.ModuleType('bascenev1lib.mainmenu')
        mainmenu_module._classiccatalogassets = types.SimpleNamespace(
            textures=types.SimpleNamespace(
                lake_frigid_preview=winter_texture_handle))
        root_assets_module = types.ModuleType('bascenev1lib')
        root_assets_module.__path__ = []
        namespace = {
            'sys': sys,
            '_CFG_THEME': 'BetterParty_Theme',
            '_CFG_WINTER_MENU': 'BetterParty_WinterMenu',
            '_CFG_LEGACY_HOLIDAY_MENU': 'BetterParty_HolidayMenu',
            '_winter_menu_enabled': (
                lambda: bool(config.get('BetterParty_WinterMenu', True))),
            '_print_exception': failures.append,
            '_winter_diagnostic': diagnostics.append,
            'bs': bs,
            'babase': types.SimpleNamespace(
                app=types.SimpleNamespace(config=config)),
        }
        _load_nodes(namespace, {'_fr_install_winter_map_hook'})

        with mock.patch.dict(sys.modules, {
                'bascenev1lib': root_assets_module,
                'bascenev1lib.mainmenu': mainmenu_module}):
            namespace['_fr_install_winter_map_hook'](
                FakeMainMenuActivity,
                winter_texture_handle=None,
                maps_module=maps_module)
            activity = FakeMainMenuActivity()
            activity.on_transition_in()
        self.assertIsInstance(activity.map, FakeThePad)
        self.assertEqual(events, ['pad-preload', 'pad-assets', 'lake-assets'])
        self.assertEqual(created_nodes[0].attrs['mesh'], 'pad-mesh')
        self.assertEqual(
            created_nodes[0].attrs['color_texture'], 'lake-frigid-texture')
        self.assertNotIn('scale', created_nodes[0].attrs)
        self.assertEqual(created_nodes[1].attrs['mesh'], 'menu-bgmesh')
        self.assertEqual(
            created_nodes[1].attrs['color_texture'], 'lake-frigid-preview')
        self.assertEqual(created_nodes[2].attrs['mesh'], 'pad-mesh')
        self.assertEqual(
            created_nodes[2].attrs['color_texture'],
            'lake-frigid-reflections')
        self.assertTrue(created_nodes[2].attrs['overlay'])
        self.assertEqual(created_nodes[2].attrs['opacity'], 0.12)
        self.assertEqual(activity.map.background.color, (0.72, 0.82, 1.0))
        self.assertEqual(globalsnode.tint, (0.96, 0.99, 1.06))
        self.assertEqual(globalsnode.ambient_color, (1.0, 1.02, 1.08))
        self.assertEqual(globalsnode.vignette_outer, (0.62, 0.70, 0.84))
        self.assertEqual(globalsnode.vignette_inner, (0.96, 0.98, 1.0))
        self.assertIs(maps_module.ThePad, FakeThePad)
        self.assertEqual(FakeMainMenuActivity._epw_winter_map_patch_version, 1)

        lake_asset_missing['value'] = True
        preview_asset_missing['value'] = True
        activity.on_transition_in()
        self.assertEqual(created_nodes[3].attrs['color_texture'], 'wood-texture')
        self.assertEqual(created_nodes[4].attrs['color_texture'], 'menu-bgtex')
        self.assertEqual(len(failures), 2)
        self.assertIn('Lake Frigid platform texture loaded', diagnostics)
        self.assertIn('Lake Frigid menu backdrop loaded', diagnostics)
        self.assertIn('frozen lake reflections loaded on native pad', diagnostics)
        self.assertIn('winter menu scene hook installed', diagnostics)

        config['BetterParty_WinterMenu'] = False
        activity.on_transition_in()
        self.assertIsInstance(activity.map, FakeThePad)
        self.assertTrue(activity.map.main_menu_style)
        self.assertEqual(events[-1], 'pad-assets')

    def test_winter_theme_uses_no_garland_or_lights(self):
        window_class = next(
            node for node in SOURCE_TREE.body
            if isinstance(node, ast.ClassDef)
            and node.name == 'BetterPartyWindow')
        method_names = {
            node.name for node in window_class.body
            if isinstance(node, ast.FunctionDef)}
        self.assertFalse(any(
            'garland' in name or 'holiday_decoration' in name
            or 'holiday_light' in name for name in method_names))
        self.assertFalse(any(
            isinstance(node, ast.FunctionDef)
            and node.name == '_fr_install_holiday_logo_hook'
            for node in SOURCE_TREE.body))

    def test_inbox_window_is_tracked_and_not_opened_twice(self):
        state = types.SimpleNamespace(inbox_window=None)
        opened = []

        class FakeInboxWindow:
            def __init__(self):
                opened.append(True)
                state.inbox_window = self

        namespace = {
            '_FR': state,
            '_FrInboxWindow': FakeInboxWindow,
        }
        def delayed_sync(_callback):
            raise AssertionError('opening the inbox must not wait for sync')
        state.refresh_friends = delayed_sync
        _load_friend_nodes(namespace, {'_fr_open_inbox'})

        namespace['_fr_open_inbox']()
        namespace['_fr_open_inbox']()

        self.assertEqual(opened, [True])
        self.assertIsInstance(state.inbox_window, FakeInboxWindow)

    def test_inbox_replaces_a_stale_closed_window_reference(self):
        opened = []

        class FakeInboxWindow:
            def __init__(self):
                opened.append(True)
                self._root = types.SimpleNamespace(exists=lambda: True)
                state.inbox_window = self

        stale = types.SimpleNamespace(
            _root=types.SimpleNamespace(exists=lambda: False))
        state = types.SimpleNamespace(inbox_window=stale)
        namespace = {'_FR': state, '_FrInboxWindow': FakeInboxWindow}
        _load_friend_nodes(namespace, {'_fr_open_inbox'})

        namespace['_fr_open_inbox']()

        self.assertEqual(opened, [True])
        self.assertIsInstance(state.inbox_window, FakeInboxWindow)

    def test_check_it_out_opens_chat_without_a_party_window(self):
        friend = {'key': 'friend-key', 'name': 'Friend'}
        opened = []
        reads = []
        finishes = []
        state = types.SimpleNamespace(
            party=None,
            find=lambda key: friend if key == 'friend-key' else None)
        namespace = {
            '_FR': state,
            '_fr_open_chat': lambda party, target: opened.append(
                (party, target)),
        }
        _load_friend_nodes(namespace, {'_fr_open_inbox_chat'})
        _load_friend_method(namespace, '_FrInboxAlert', '_open_chat')
        _load_friend_method(namespace, '_FrInboxWindow', '_open')

        alert = types.SimpleNamespace(
            _peer='friend-key', _finish=lambda: finishes.append(True))
        namespace['_open_chat'](alert)
        item = {'p': 'friend-key'}
        inbox = types.SimpleNamespace(
            _read=lambda value: reads.append(value),
            close=lambda: finishes.append('closed'))
        namespace['_open'](inbox, item)

        self.assertEqual(opened, [(None, friend), (None, friend)])
        self.assertEqual(finishes, [True, 'closed'])
        self.assertEqual(reads, [item])

    def test_check_it_out_refreshes_missing_friend_before_opening_chat(self):
        friend = {'key': 'friend-key', 'name': 'Friend'}
        opened = []
        state = types.SimpleNamespace(party=None, friend=None)
        state.find = lambda key: (
            state.friend if key == 'friend-key' else None)

        def refresh(callback):
            state.friend = friend
            callback({'status': 200})

        state.refresh_friends = refresh
        namespace = {
            '_FR': state,
            '_fr_open_chat': lambda party, target: opened.append(
                (party, target)),
            'bui': types.SimpleNamespace(
                screenmessage=lambda *args, **kwargs: None),
        }
        _load_friend_nodes(namespace, {'_fr_open_inbox_chat'})

        namespace['_fr_open_inbox_chat']('friend-key')

        self.assertEqual(opened, [(None, friend)])

    def test_profile_close_control_is_at_right_of_centered_title(self):
        friends_tree = ast.parse(_friends_source())
        profile_class = next(
            node for node in friends_tree.body
            if isinstance(node, ast.ClassDef) and node.name == '_FrProfile')
        init = next(
            node for node in profile_class.body
            if isinstance(node, ast.FunctionDef) and node.name == '__init__')
        close_button = next(
            node for node in ast.walk(init)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == 'buttonwidget'
            and any(keyword.arg == 'icon' for keyword in node.keywords))
        close_position = next(
            keyword.value for keyword in close_button.keywords
            if keyword.arg == 'position')
        title = next(
            node for node in ast.walk(init)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == 'self'
            and node.func.attr == 'text'
            and any(keyword.arg == 'text'
                    and isinstance(keyword.value, ast.IfExp)
                    for keyword in node.keywords))
        title_position = next(
            keyword.value for keyword in title.keywords
            if keyword.arg == 'position')

        self.assertEqual(ast.unparse(close_position.elts[0]), 'W - 56')
        self.assertEqual(ast.unparse(title_position.elts[0]), 'W / 2')

    def test_winter_profile_has_blue_frame_and_snowflake_badge(self):
        friends_tree = ast.parse(_friends_source())
        profile_class = next(
            node for node in friends_tree.body
            if isinstance(node, ast.ClassDef) and node.name == '_FrProfile')
        build_head = next(
            node for node in profile_class.body
            if isinstance(node, ast.FunctionDef) and node.name == '_build_head')
        avatar_call = next(
            node for node in ast.walk(build_head)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == '_fr_avatar_btn')
        frame_color = next(
            keyword.value for keyword in avatar_call.keywords
            if keyword.arg == 'frame_color')
        snowflake = next(
            node for node in ast.walk(build_head)
            if isinstance(node, ast.Constant) and node.value == '❄')

        self.assertEqual(ast.unparse(frame_color), '(0.3, 0.72, 1.0)')
        self.assertIsNotNone(snowflake)

    def test_overlay_close_releases_tracked_inbox_reference(self):
        class FakeOverlay:
            _root = types.SimpleNamespace(exists=lambda: True)

        overlay = FakeOverlay()
        state = types.SimpleNamespace(inbox_window=overlay)
        edits = []
        namespace = {
            '_FR': state,
            'bui': types.SimpleNamespace(
                containerwidget=lambda **kwargs: edits.append(kwargs)),
            '_print_exception': lambda _message: self.fail(
                'valid inbox transition unexpectedly failed'),
        }
        _load_method(namespace, '_Overlay', 'close')

        namespace['close'](overlay)

        self.assertEqual(
            edits, [{'edit': overlay._root, 'transition': 'out_scale'}])
        self.assertIsNone(state.inbox_window)

    def test_party_window_close_also_closes_inbox_overlay(self):
        inbox_closes = []
        inbox = types.SimpleNamespace(
            close=lambda: inbox_closes.append(True))
        window = types.SimpleNamespace(
            _closing=False,
            _menu_popup=None,
            _accent_btns=[],
            _update_timer=object(),
            _fx_timer=object(),
            _root_widget=types.SimpleNamespace(exists=lambda: True))
        state = types.SimpleNamespace(party=None, inbox_window=inbox)
        snow_clears = []
        namespace = {
            '_FR': state,
            '_ACTIVE_PARTY_WINDOW': window,
            '_epw_snow_clear': lambda target: snow_clears.append(target),
            '_surface_button_forget': lambda _button: None,
            '_tex_forget_parent': lambda _parent: None,
            '_print_exception': lambda _message: self.fail(
                'inbox teardown unexpectedly failed'),
            'bui': types.SimpleNamespace(
                containerwidget=lambda **_kwargs: None),
        }
        _load_method(namespace, 'BetterPartyWindow', 'close')

        namespace['close'](window)

        self.assertEqual(inbox_closes, [True])
        self.assertTrue(window._closing)
        self.assertEqual(snow_clears, [window])

    def test_party_window_close_does_not_read_deleted_root_state(self):
        class DeletedRoot:
            def __init__(self):
                self.transitioning_out_reads = 0

            def exists(self):
                return False

            @property
            def transitioning_out(self):
                self.transitioning_out_reads += 1
                return False

        deleted_root = DeletedRoot()
        window = types.SimpleNamespace(
            _closing=False,
            _menu_popup=None,
            _accent_btns=[],
            _update_timer=object(),
            _fx_timer=object(),
            _root_widget=deleted_root)
        container_edits = []
        namespace = {
            '_FR': types.SimpleNamespace(party=None),
            '_ACTIVE_PARTY_WINDOW': window,
            '_epw_snow_clear': lambda _target: None,
            '_surface_button_forget': lambda _button: None,
            '_tex_forget_parent': lambda _parent: None,
            'bui': types.SimpleNamespace(
                containerwidget=lambda **kwargs: container_edits.append(kwargs)),
        }
        _load_method(namespace, 'BetterPartyWindow', 'close')

        namespace['close'](window)

        self.assertTrue(window._closing)
        self.assertIsNone(namespace['_ACTIVE_PARTY_WINDOW'])
        self.assertEqual(deleted_root.transitioning_out_reads, 0)
        self.assertEqual(container_edits, [])

    def test_party_window_close_transitions_without_transitioning_out_query(self):
        class TransitioningRoot:
            def exists(self):
                return True

            @property
            def transitioning_out(self):
                raise AssertionError('must not query transitioning_out')

        window = types.SimpleNamespace(
            _closing=False,
            _menu_popup=None,
            _accent_btns=[],
            _update_timer=object(),
            _fx_timer=object(),
            _root_widget=TransitioningRoot())
        edits = []
        logs = []
        namespace = {
            '_FR': types.SimpleNamespace(party=None),
            '_ACTIVE_PARTY_WINDOW': window,
            '_epw_snow_clear': lambda _target: None,
            '_surface_button_forget': lambda _button: None,
            '_tex_forget_parent': lambda _parent: None,
            '_print_exception': logs.append,
            'bui': types.SimpleNamespace(
                containerwidget=lambda **kwargs: edits.append(kwargs)),
        }
        _load_method(namespace, 'BetterPartyWindow', 'close')

        namespace['close'](window)

        self.assertEqual(
            edits, [{'edit': window._root_widget, 'transition': 'out_scale'}])
        self.assertEqual(logs, [])

    def test_party_window_close_logs_transition_failure(self):
        root = types.SimpleNamespace(exists=lambda: True)
        window = types.SimpleNamespace(
            _closing=False,
            _menu_popup=None,
            _accent_btns=[],
            _update_timer=object(),
            _fx_timer=object(),
            _root_widget=root)
        logs = []
        fail = [True]
        edits = []

        def transition(**kwargs):
            edits.append(kwargs)
            if fail[0]:
                raise RuntimeError('desktop widget transition failed')

        namespace = {
            '_FR': types.SimpleNamespace(party=None),
            '_ACTIVE_PARTY_WINDOW': window,
            '_epw_snow_clear': lambda _target: None,
            '_surface_button_forget': lambda _button: None,
            '_tex_forget_parent': lambda _parent: None,
            '_print_exception': logs.append,
            'bui': types.SimpleNamespace(containerwidget=transition),
        }
        _load_method(namespace, 'BetterPartyWindow', 'close')

        namespace['close'](window)

        self.assertEqual(logs, ['BetterParty: close transition failed'])
        self.assertFalse(window._closing)
        self.assertIs(namespace['_ACTIVE_PARTY_WINDOW'], window)

        fail[0] = False
        namespace['close'](window)
        self.assertTrue(window._closing)
        self.assertIsNone(namespace['_ACTIVE_PARTY_WINDOW'])
        self.assertEqual(len(edits), 2)

    def test_party_close_control_uses_native_button_activation(self):
        party_class = next(
            node for node in SOURCE_TREE.body
            if isinstance(node, ast.ClassDef)
            and node.name == 'BetterPartyWindow')
        build = next(
            node for node in party_class.body
            if isinstance(node, ast.FunctionDef) and node.name == '_build')
        close_assignment = next(
            node for node in ast.walk(build)
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Attribute)
                    and target.attr == '_close_btn'
                    for target in node.targets))
        call = close_assignment.value
        self.assertIsInstance(call, ast.Call)
        self.assertIsInstance(call.func, ast.Attribute)
        self.assertEqual(call.func.attr, 'buttonwidget')
        callback = next(
            keyword.value for keyword in call.keywords
            if keyword.arg == 'on_activate_call')
        self.assertIsInstance(callback, ast.Attribute)
        self.assertEqual(callback.attr, '_close_button_pressed')
        self.assertIsInstance(callback.value, ast.Name)
        self.assertEqual(callback.value.id, 'self')
        container_edits = [
            node for node in ast.walk(build)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == 'containerwidget'
            and any(keyword.arg == 'edit' for keyword in node.keywords)]
        close_registration = next(
            call for call in container_edits
            if any(keyword.arg == 'cancel_button'
                   and isinstance(keyword.value, ast.Attribute)
                   and keyword.value.attr == '_close_btn'
                   for keyword in call.keywords))
        self.assertTrue(close_registration)

    def test_party_close_button_activation_is_logged_and_closes(self):
        events = []
        window = types.SimpleNamespace(
            close=lambda: events.append('closed'))

        class CaptureLogger:
            def warning(self, message):
                events.append(message)

        namespace = {'_LOGGER': CaptureLogger()}
        _load_method(
            namespace, 'BetterPartyWindow', '_close_button_pressed')

        namespace['_close_button_pressed'](window)

        self.assertEqual(events, [
            'BetterParty: close button activated',
            'closed',
        ])

    def test_party_window_tick_releases_window_after_root_deletion(self):
        close_calls = []
        window = types.SimpleNamespace(
            _root_widget=types.SimpleNamespace(exists=lambda: False),
            close=lambda: close_calls.append(True))
        namespace = {}
        _load_method(namespace, 'BetterPartyWindow', '_tick')

        namespace['_tick'](window)

        self.assertEqual(close_calls, [True])

    def test_overlay_menu_scale_fits_mobile_height(self):
        small, medium = object(), object()
        root_options = []
        namespace = {
            'bui': types.SimpleNamespace(
                app=types.SimpleNamespace(
                    ui_v1=types.SimpleNamespace(uiscale=small)),
                UIScale=types.SimpleNamespace(SMALL=small, MEDIUM=medium),
                containerwidget=lambda **kwargs: (
                    root_options.append(kwargs) or object()),
                get_special_widget=lambda _name: object(),
                WeakCallStrict=lambda callback: callback,
                AppTimer=lambda *args, **kwargs: object()),
            '_Card': lambda *args, **kwargs: object(),
            '_palette': lambda _color: {},
            '_UI_COLOR': [(0.2, 0.3, 0.4)],
        }
        _load_method(namespace, '_Overlay', '__init__')
        overlay = types.SimpleNamespace(
            _paint=lambda: None, _tick=lambda: None, close=lambda: None)

        namespace['__init__'](
            overlay, 560, 500, [], outside_close=True)

        self.assertEqual(root_options[0]['scale'], 1.3)
        self.assertIsNone(root_options[0]['on_outside_click_call'])
        self.assertLessEqual(500 * root_options[0]['scale'], 720)

    def test_update_version_key_compares_numeric_components(self):
        namespace = {}
        _load_nodes(namespace, {'_epw_version_key'})

        key = namespace['_epw_version_key']
        self.assertGreater(key('v3.10'), key('v3.9'))
        self.assertEqual(key('v3.17'), (3, 17))

    def test_updater_uses_latest_release_asset(self):
        assignment = next(
            node for node in SOURCE_TREE.body
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name)
                and target.id == '_FR_UPDATE_REPO'
                for target in node.targets))

        self.assertEqual(
            ''.join(ast.literal_eval(assignment.value)),
            'https://github.com/DrapBS/EPW/releases/latest/download/'
            'Enhanced_PartyWindow.py')

    def test_update_polling_rearms_once_after_hot_reload(self):
        poll_assignment = next(
            node for node in SOURCE_TREE.body
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name)
                and target.id == '_EPW_UPDATE_POLL_SECONDS'
                for target in node.targets))
        poll_interval = ast.literal_eval(poll_assignment.value)
        self.assertEqual(poll_interval, 10.0)

        timers = []
        namespace = {
            '_EPW_UPDATE_TIMER': None,
            '_EPW_UPDATE_POLL_SECONDS': poll_interval,
            '_EPW_UPDATE_STATE': {
                'lock': threading.Lock(), 'busy': False},
            '_FR_UPDATE_REPO': '',
            'babase': types.SimpleNamespace(
                AppTimer=lambda delay, callback: (
                    timers.append((delay, callback)) or object())),
        }
        _load_nodes(namespace, {'_fr_update_tick', '_fr_check_update'})

        namespace['_fr_check_update']()
        namespace['_fr_check_update']()
        self.assertEqual(len(timers), 1)
        self.assertEqual(timers[0][0], poll_interval)

        timers[0][1]()
        self.assertEqual(len(timers), 2)
        self.assertIsNotNone(namespace['_EPW_UPDATE_TIMER'])


if __name__ == '__main__':
    unittest.main()
