"""Cargas de base de datos fuera del hilo de la interfaz.

Tkinter solo puede actualizarse desde el hilo principal. Esta utilidad
ejecuta la lectura (red/PostgreSQL) en un hilo aparte y entrega el resultado
al hilo de Tk mediante sondeo con ``after``, sin bloquear animaciones ni
clics mientras se espera la respuesta.
"""

import queue
import threading


class CargaAsincrona:
    """Ejecuta una lectura a la vez y avisa en el hilo de la interfaz."""

    INTERVALO_SONDEO = 40  # milisegundos

    def __init__(self, widget):
        self._widget = widget
        self._cola = None
        self._sondeo_id = None
        self._generacion = 0

    def cancelar(self):
        """Descarta la carga en curso; el hilo termina y su resultado se ignora."""
        self._generacion += 1
        self._cola = None
        if self._sondeo_id is not None:
            try:
                self._widget.after_cancel(self._sondeo_id)
            except Exception:
                pass
            self._sondeo_id = None

    def ejecutar(self, trabajo, al_terminar):
        """Corre ``trabajo`` en segundo plano y llama ``al_terminar(ok, valor)``.

        ``al_terminar`` se ejecuta siempre en el hilo principal de Tkinter.
        """
        self.cancelar()
        generacion = self._generacion
        cola = queue.Queue()
        self._cola = cola

        try:
            if not self._widget.winfo_exists():
                return
        except Exception:
            return

        def correr():
            try:
                cola.put((True, trabajo()))
            except Exception as error:  # se muestra en el hilo principal
                cola.put((False, error))

        threading.Thread(
            target=correr,
            name="cbtf-carga-bd",
            daemon=True,
        ).start()

        def revisar():
            self._sondeo_id = None
            if generacion != self._generacion:
                return
            try:
                ok, valor = cola.get_nowait()
            except queue.Empty:
                try:
                    if not self._widget.winfo_exists():
                        return
                except Exception:
                    return
                try:
                    self._sondeo_id = self._widget.after(
                        self.INTERVALO_SONDEO, revisar
                    )
                except Exception:
                    return
                return

            self._cola = None
            al_terminar(ok, valor)

        try:
            self._sondeo_id = self._widget.after(self.INTERVALO_SONDEO, revisar)
        except Exception:
            pass
