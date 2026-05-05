import subprocess
import time
import sys

# configuration
PRIMARY = "eth0"
BACKUP = "eth1"
CHECK_IP = "8.8.8.8"


def reset_usb_controller():
    """Apaga y enciende la energía de los puertos USB para revivir módems colgados.

    Requiere: sudo apt install uhubctl
    """
    print("⚡ DETECTADO: eth1 no existe. Iniciando RCP eléctrico (uhubctl)...")

    try:
        # 1. APAGAR CORRIENTE (Corte total)
        # El '-l 2' es el hub USB de la RPi 4. '-a 0' es apagar.
        print("   🔌 Cortando energía USB...")
        subprocess.run(["uhubctl", "-l", "2", "-a", "0"], stdout=subprocess.DEVNULL, check=False)

        # Esperamos 3 segundos para que los capacitores se descarguen
        time.sleep(3)

        # 2. ENCENDER CORRIENTE
        print("   💡 Restaurando energía USB...")
        subprocess.run(["uhubctl", "-l", "2", "-a", "1"], stdout=subprocess.DEVNULL, check=False)

        # 3. TIEMPO DE ARRANQUE (CRÍTICO)
        # Los módems 4G tardan entre 10 y 20 segundos en arrancar su sistema interno.
        print("   ⏳ Esperando 15 segundos a que el módem arranque...")
        time.sleep(15)

    except FileNotFoundError:
        print("❌ ERROR: No tienes instalado 'uhubctl'. Instálalo con apt.")
    except Exception as e:
        print(f"❌ Error crítico en reset USB: {e}")


def check_internet(interface: str) -> bool:
    try:
        subprocess.check_call(
            ["ping", "-I", interface, "-c", "2", "-w", "3", CHECK_IP],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except subprocess.CalledProcessError:
        return False


def set_metric(interface: str, metric: int) -> None:
    try:
        subprocess.run(["sudo", "ifmetric", interface, str(metric)], check=True)
    except subprocess.CalledProcessError:
        print(f"Error: No se puede establecer metrica en {interface}")

    time.sleep(10)


def main():
    print("--- iniciando sistema de fail over ---")
    print(f"Fail Over start!! primario: {PRIMARY} | respaldo: {BACKUP}")

    subprocess.run(["sudo", "ip", "link", "set", BACKUP, "up"], check=False)

    while True:
        if check_internet(PRIMARY):
            print("wifi starlink")
            set_metric(PRIMARY, 10)
            set_metric(BACKUP, 100)
        else:
            print("cambiando a respaldo")
            set_metric(PRIMARY, 1000)
            set_metric(BACKUP, 5)


if __name__ == "__main__":
    # Si el interfaz BACKUP no existe, intenta revivir el modem USB
    # (opcional: puedes cambiar esta lógica a tu gusto)
    if len(sys.argv) > 1 and sys.argv[1] == "--reset-usb":
        reset_usb_controller()

    main()
