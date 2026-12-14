import ast
import pathlib
import time
import types
import unittest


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


if __name__ == '__main__':
    unittest.main()
