import os
import sys
import shutil
import platform
import tempfile
import ctypes
from pathlib import Path
from datetime import datetime

# ──────────────────────────────────────────────
#  Verificação de compatibilidade: Windows 10/11 64-bit
# ──────────────────────────────────────────────

def check_compatibility():
    if platform.system() != "Windows":
        print("[ERRO] Este programa funciona apenas no Windows 10 e 11 64-bit.")
        input("Pressione Enter para sair...")
        sys.exit(1)

    if platform.machine() != "AMD64":
        print("[ERRO] Este programa requer Windows 64-bit.")
        input("Pressione Enter para sair...")
        sys.exit(1)

    version = platform.version()
    build = int(platform.version().split(".")[-1])

    # Windows 10 build mínimo: 10240 | Windows 11 build mínimo: 22000
    if build < 10240:
        print("[ERRO] Versão do Windows não suportada. Use Windows 10 ou 11 64-bit.")
        input("Pressione Enter para sair...")
        sys.exit(1)

check_compatibility()

# ──────────────────────────────────────────────
#  Utilitários
# ──────────────────────────────────────────────

def get_size(path: Path) -> int:
    """Retorna o tamanho total em bytes de um diretório ou arquivo."""
    total = 0
    try:
        if path.is_file():
            return path.stat().st_size
        for item in path.rglob("*"):
            try:
                if item.is_file():
                    total += item.stat().st_size
            except Exception:
                pass
    except Exception:
        pass
    return total

def format_size(size_bytes: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"

def separator(char="─", length=50):
    print(char * length)

# ──────────────────────────────────────────────
#  Alvos de limpeza
# ──────────────────────────────────────────────

TARGETS = {
    "temp_user":    Path(os.environ.get("TEMP", "")),
    "temp_windows": Path("C:/Windows/Temp"),
    "prefetch":     Path("C:/Windows/Prefetch"),
    "recycle_bin":  Path("C:/$Recycle.Bin"),
}

BROWSER_CACHES = {
    "Chrome":  Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/User Data/Default/Cache",
    "Edge":    Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Edge/User Data/Default/Cache",
    "Firefox": Path(os.environ.get("LOCALAPPDATA", "")) / "Mozilla/Firefox/Profiles",
}

# ──────────────────────────────────────────────
#  Funções de limpeza
# ──────────────────────────────────────────────

def clean_directory(path: Path, label: str) -> int:
    """Remove o conteúdo de um diretório. Retorna bytes liberados."""
    freed = 0
    if not path.exists():
        print(f"  [SKIP] {label}: diretório não encontrado.")
        return 0

    before = get_size(path)
    errors = 0

    for item in path.iterdir():
        try:
            if item.is_file() or item.is_symlink():
                item.unlink()
                freed += item.stat().st_size if item.exists() else 0
            elif item.is_dir():
                size = get_size(item)
                shutil.rmtree(item, ignore_errors=True)
                freed += size
        except Exception:
            errors += 1

    after = get_size(path)
    actually_freed = before - after
    status = "OK" if errors == 0 else f"OK (com {errors} erros de permissão)"
    print(f"  [{status}] {label}: {format_size(actually_freed)} liberados")
    return actually_freed

def empty_recycle_bin() -> None:
    """Esvazia a Lixeira usando a API do Windows."""
    try:
        SHERB_NOCONFIRMATION = 0x00000001
        SHERB_NOPROGRESSUI   = 0x00000002
        SHERB_NOSOUND        = 0x00000004
        ctypes.windll.shell32.SHEmptyRecycleBinW(
            None, None,
            SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND
        )
        print("  [OK] Lixeira esvaziada.")
    except Exception as e:
        print(f"  [ERRO] Não foi possível esvaziar a lixeira: {e}")

def clean_browser_caches() -> int:
    freed = 0
    for browser, cache_path in BROWSER_CACHES.items():
        if cache_path.exists():
            freed += clean_directory(cache_path, f"Cache {browser}")
        else:
            print(f"  [SKIP] Cache {browser}: não encontrado.")
    return freed

# ──────────────────────────────────────────────
#  Interface de texto
# ──────────────────────────────────────────────

def print_banner():
    separator("═")
    print("  WinCleaner — Limpador Automático de Arquivos")
    print("  Compatível com Windows 10 e 11 64-bit")
    print(f"  {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    separator("═")

def menu():
    print("\nEscolha o que deseja limpar:\n")
    print("  [1] Arquivos temporários do usuário")
    print("  [2] Arquivos temporários do Windows")
    print("  [3] Prefetch do Windows")
    print("  [4] Lixeira")
    print("  [5] Caches de navegadores (Chrome, Edge, Firefox)")
    print("  [6] LIMPEZA COMPLETA (todos os itens acima)")
    print("  [0] Sair\n")

def run():
    print_banner()

    is_admin = ctypes.windll.shell32.IsUserAnAdmin()
    if not is_admin:
        print("\n[AVISO] Execute como Administrador para resultados completos.\n")

    while True:
        menu()
        choice = input("Opção: ").strip()
        total_freed = 0

        separator()

        if choice == "1":
            total_freed += clean_directory(TARGETS["temp_user"], "Temp do Usuário")

        elif choice == "2":
            total_freed += clean_directory(TARGETS["temp_windows"], "Temp do Windows")

        elif choice == "3":
            total_freed += clean_directory(TARGETS["prefetch"], "Prefetch")

        elif choice == "4":
            empty_recycle_bin()

        elif choice == "5":
            total_freed += clean_browser_caches()

        elif choice == "6":
            total_freed += clean_directory(TARGETS["temp_user"],    "Temp do Usuário")
            total_freed += clean_directory(TARGETS["temp_windows"], "Temp do Windows")
            total_freed += clean_directory(TARGETS["prefetch"],     "Prefetch")
            empty_recycle_bin()
            total_freed += clean_browser_caches()

        elif choice == "0":
            print("\nSaindo... Até logo!")
            break

        else:
            print("Opção inválida. Tente novamente.")
            continue

        separator()
        if total_freed > 0:
            print(f"\n✔ Total liberado: {format_size(total_freed)}\n")

        input("Pressione Enter para continuar...")

# ──────────────────────────────────────────────

if __name__ == "__main__":
    run()