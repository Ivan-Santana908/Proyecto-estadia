"""
Script de verificación de instalación y dependencias
Asegura que todo está correctamente configurado
"""

import sys
import subprocess
from pathlib import Path


class InstallationChecker:
    """Verifica que la instalación del proyecto es correcta"""

    def __init__(self):
        self.errors = []
        self.warnings = []
        self.success_count = 0

    def check_python_version(self):
        """Verificar versión de Python"""
        print("📍 Verificando versión de Python...", end=" ")

        version = sys.version_info
        if version.major == 3 and version.minor >= 9:
            print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
            self.success_count += 1
        else:
            self.errors.append(
                f"Python 3.9+ requerido, tienes {version.major}.{version.minor}"
            )
            print(f"❌ Python {version.major}.{version.minor}")

    def check_pip(self):
        """Verificar pip"""
        print("📍 Verificando pip...", end=" ")

        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                version = result.stdout.strip().split("\n")[0]
                print(f"✅ {version}")
                self.success_count += 1
            else:
                self.errors.append("pip no disponible")
                print("❌")
        except Exception as e:
            self.errors.append(f"Error verificando pip: {str(e)}")
            print("❌")

    def check_venv(self):
        """Verificar entorno virtual"""
        print("📍 Verificando entorno virtual...", end=" ")

        if hasattr(sys, "real_prefix") or (
            hasattr(sys, "base_prefix") and sys.base_prefix != sys.prefix
        ):
            print("✅ Entorno virtual activo")
            self.success_count += 1
        else:
            self.warnings.append("No estás en un entorno virtual")
            print("⚠️ No detectado (recomendado)")

    def check_requirements(self):
        """Verificar dependencias principales"""
        print("📍 Verificando dependencias principales...")

        required_packages = {
            "fastapi": "FastAPI",
            "pydantic": "Pydantic",
            "uvicorn": "Uvicorn",
            "aiohttp": "aiohttp",
        }

        for package, name in required_packages.items():
            print(f"   • {name}...", end=" ")
            try:
                __import__(package)
                print("✅")
                self.success_count += 1
            except ImportError:
                self.errors.append(f"Falta instalar {name}")
                print("❌")

    def check_project_structure(self):
        """Verificar estructura del proyecto"""
        print("📍 Verificando estructura del proyecto...")

        required_dirs = [
            "ivr_system",
            "ivr_system/core",
            "ivr_system/modules",
            "ivr_system/api",
            "ivr_system/models",
        ]

        for directory in required_dirs:
            path = Path(directory)
            if path.exists():
                print(f"   ✅ {directory}/")
                self.success_count += 1
            else:
                self.errors.append(f"Falta directorio: {directory}")
                print(f"   ❌ {directory}/")

    def check_config_file(self):
        """Verificar archivo de configuración"""
        print("📍 Verificando archivo de configuración...", end=" ")

        if Path(".env").exists():
            print("✅ .env existe")
            self.success_count += 1
        elif Path(".env.example").exists():
            self.warnings.append("Copia .env.example a .env")
            print("⚠️ Solo existe .env.example")
        else:
            self.errors.append("Falta archivo .env")
            print("❌")

    def check_main_file(self):
        """Verificar archivo main.py"""
        print("📍 Verificando archivo principal...", end=" ")

        if Path("ivr_system/main.py").exists():
            print("✅ main.py existe")
            self.success_count += 1
        else:
            self.errors.append("Falta ivr_system/main.py")
            print("❌")

    def run_all_checks(self):
        """Ejecutar todas las verificaciones"""
        print("\n" + "="*80)
        print("🔍 VERIFICACIÓN DE INSTALACIÓN DEL SISTEMA IVR")
        print("="*80 + "\n")

        self.check_python_version()
        self.check_pip()
        self.check_venv()
        self.check_requirements()
        self.check_project_structure()
        self.check_config_file()
        self.check_main_file()

        print("\n" + "="*80)
        print(f"✅ Verificaciones exitosas: {self.success_count}")

        if self.warnings:
            print(f"⚠️ Advertencias: {len(self.warnings)}")
            for warning in self.warnings:
                print(f"   • {warning}")

        if self.errors:
            print(f"❌ Errores: {len(self.errors)}")
            for error in self.errors:
                print(f"   • {error}")
            print("\n" + "="*80)
            print("❌ Por favor, soluciona los errores antes de continuar")
            print("="*80 + "\n")
            return False
        else:
            print("\n" + "="*80)
            print("✅ ¡INSTALACIÓN LISTA!")
            print("\nPróximo paso: ejecuta")
            print("  python -m uvicorn ivr_system.main:app --reload")
            print("\nO usa el script de demostración:")
            print("  python demo.py")
            print("="*80 + "\n")
            return True


def main():
    """Función principal"""
    try:
        checker = InstallationChecker()
        success = checker.run_all_checks()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Error durante verificación: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
