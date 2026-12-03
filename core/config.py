"""配置管理：加载 / 保存 config.json，含默认值合并与应用数据目录定位。

打包后所有用户数据（config.json、blank.pdf、排版生成的 PDF）存放在
操作系统标准的应用数据目录下；开发模式存放在项目内 data/ 目录：
"""
import json
import os
import platform
import shutil
import sys

APP_NAME = 'PrintHelper'

# 旧版默认值（相对路径占位），用于自动迁移
_LEGACY_SUMATRA = 'SumatraPDF.exe'


def _system_data_dir() -> str:
    """操作系统标准的应用数据目录（不自动创建）。"""
    system = platform.system()
    if system == 'Windows':
        base = os.environ.get('APPDATA') or os.path.expanduser('~')
    elif system == 'Darwin':
        base = os.path.join(os.path.expanduser('~'), 'Library', 'Application Support')
    else:
        base = os.environ.get('XDG_DATA_HOME') or os.path.join(
            os.path.expanduser('~'), '.local', 'share')
    return os.path.join(base, APP_NAME)


def get_app_data_dir() -> str:
    """返回应用数据目录（自动创建）。

    打包后使用系统标准数据目录；开发模式使用项目内 data/ 目录，
    避免开发环境（IDE 沙箱等）对系统目录的写入限制。
    """
    if getattr(sys, 'frozen', False):
        app_dir = _system_data_dir()
    else:
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        app_dir = os.path.join(project_root, 'data')
    os.makedirs(app_dir, exist_ok=True)
    return app_dir


# 用户数据目录（config.json、blank.pdf、排版 PDF 均存放在此）
APP_DATA_DIR = get_app_data_dir()


def _migrate_legacy_files() -> None:
    """开发模式首次运行时，把系统数据目录里的旧文件迁移到项目 data/。"""
    if getattr(sys, 'frozen', False):
        return
    legacy_dir = _system_data_dir()
    if not os.path.isdir(legacy_dir):
        return
    for name in ('config.json', 'blank.pdf'):
        src = os.path.join(legacy_dir, name)
        dst = os.path.join(APP_DATA_DIR, name)
        if os.path.exists(src) and not os.path.exists(dst):
            try:
                shutil.copy2(src, dst)
            except OSError as e:
                print(f'迁移旧文件失败 {name}: {e}')


_migrate_legacy_files()

CONFIG_PATH = os.path.join(APP_DATA_DIR, 'config.json')


def get_bundled_sumatra() -> str:
    """返回随软件分发的 SumatraPDF 路径（<app>/assets/SumatraPDF.exe）。

    兼容 PyInstaller 打包：frozen 时取 _MEIPASS 解包目录（onefile）
    或 exe 所在目录（onedir）。
    """
    if getattr(sys, 'frozen', False):
        base = getattr(sys, '_MEIPASS', '') or os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, 'assets', 'SumatraPDF.exe')


# 随软件分发的 SumatraPDF（assets 文件夹），作为默认打印后端
BUNDLED_SUMATRA = get_bundled_sumatra()

DEFAULT_CONFIG = {
    'api_key': '01fae03c2e9f4f85a3e8e1325b24aa86.FaUTjGXeZPCHbKoe',
    'api_url': 'https://open.bigmodel.cn/api/paas/v4/layout_parsing',
    'sumatra_path': BUNDLED_SUMATRA,
    'blank_pdf_path': os.path.join(APP_DATA_DIR, 'blank.pdf'),
    'static_folder': os.path.join(APP_DATA_DIR, 'output'),
    'printers': []
}

# 需要把相对路径转换为绝对路径的配置项（相对于 APP_DATA_DIR）
_PATH_KEYS = ('blank_pdf_path', 'static_folder')


class ConfigManager:
    """负责 config.json 的读写与默认值合并。"""

    def __init__(self, config_path: str = CONFIG_PATH):
        self.config_path = config_path
        self.config = self._load()
        self._ensure_dirs()

    def _load(self) -> dict:
        config = DEFAULT_CONFIG.copy()
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                for key, value in DEFAULT_CONFIG.items():
                    if key not in data:
                        data[key] = value
                config.update(data)
            except Exception as e:  # noqa: BLE001
                print(f'加载配置文件失败: {e}')
        else:
            self._write(config)
        # 迁移旧默认占位值/空值：指向随软件分发的 assets/SumatraPDF.exe
        if config.get('sumatra_path', '') in ('', _LEGACY_SUMATRA):
            config['sumatra_path'] = BUNDLED_SUMATRA
        self._resolve_paths(config)
        return config

    def _resolve_paths(self, config: dict) -> None:
        """把相对路径配置项解析为绝对路径（相对于 APP_DATA_DIR，仅内存中）。"""
        for key in _PATH_KEYS:
            if key in config and config[key]:
                path = config[key]
                if not os.path.isabs(path):
                    config[key] = os.path.normpath(os.path.join(APP_DATA_DIR, path))

    def _ensure_dirs(self) -> None:
        """确保输出目录存在。"""
        output_dir = self.config.get('static_folder', '')
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

    def _write(self, config: dict) -> None:
        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)

    def save(self) -> None:
        """把当前配置写回 config.json。"""
        self._write(self.config)
        self._ensure_dirs()

    def get(self, key: str, default=None):
        return self.config.get(key, default)

    def set(self, key: str, value) -> None:
        self.config[key] = value
