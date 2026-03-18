# client_tk.py
import tkinter as tk
from tkinter import messagebox, ttk
import socketio
import threading
from queue import Queue
import time

log_queue = Queue()

sio = socketio.Client()

conectado = False

@sio.event
def connect():
    global conectado
    print("Conectado al servidor")
    conectado = True

    if 'root' in globals():
        root.after(0, lambda: app.habilitar_botones(True))

@sio.event
def disconnect():
    global conectado
    print("Desconectado del servidor")
    conectado = False
    if 'root' in globals():
        root.after(0, lambda: app.habilitar_botones(False))

@sio.on('nuevo_log')
def on_nuevo_log(data):
    log_queue.put(data)

def conectar_servidor():
    try:
        sio.connect('http://localhost:8081')
        sio.wait()  
    except Exception as e:
        print("Error conectando:", e)

threading.Thread(target=conectar_servidor, daemon=True).start()

class Aplicacion:
    def __init__(self, root):
        self.root = root
        self.root.title("Auditoría de Empleados")
        
        self.nombre_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.usuario_seleccionado_id = None
        

        frame_estado = ttk.Frame(root)
        frame_estado.pack(fill="x", padx=10, pady=5)
        self.label_estado = ttk.Label(frame_estado, text="Conectando al servidor...", foreground="orange")
        self.label_estado.pack(side="left")
        

        frame_entry = ttk.LabelFrame(root, text="Datos del Usuario")
        frame_entry.pack(padx=10, pady=5, fill="x")
        
        ttk.Label(frame_entry, text="Nombre:").grid(row=0, column=0, sticky="w", padx=5, pady=2)
        self.entry_nombre = ttk.Entry(frame_entry, textvariable=self.nombre_var, width=30)
        self.entry_nombre.grid(row=0, column=1, padx=5, pady=2)
        
        ttk.Label(frame_entry, text="Email:").grid(row=1, column=0, sticky="w", padx=5, pady=2)
        self.entry_email = ttk.Entry(frame_entry, textvariable=self.email_var, width=30)
        self.entry_email.grid(row=1, column=1, padx=5, pady=2)
        
        # Botones
        frame_buttons = ttk.Frame(root)
        frame_buttons.pack(pady=5)
        self.btn_crear = ttk.Button(frame_buttons, text="Crear Usuario", command=self.crear_usuario, state='disabled')
        self.btn_crear.pack(side="left", padx=5)
        self.btn_actualizar = ttk.Button(frame_buttons, text="Actualizar Usuario", command=self.actualizar_usuario, state='disabled')
        self.btn_actualizar.pack(side="left", padx=5)
        self.btn_eliminar = ttk.Button(frame_buttons, text="Eliminar Usuario", command=self.eliminar_usuario, state='disabled')
        self.btn_eliminar.pack(side="left", padx=5)
        
        # Lista de usuarios (simulada)
        ttk.Label(root, text="Usuarios (selecciona uno para actualizar/eliminar):").pack(pady=2)
        self.lista_usuarios = tk.Listbox(root, height=5)
        self.lista_usuarios.pack(padx=10, pady=5, fill="both", expand=True)
        self.lista_usuarios.bind('<<ListboxSelect>>', self.seleccionar_usuario)
        
        # Logs en tiempo real
        ttk.Label(root, text="Logs de acciones:").pack(pady=2)
        self.lista_logs = tk.Listbox(root, height=10)
        self.lista_logs.pack(padx=10, pady=5, fill="both", expand=True)
        
        self.procesar_cola()
    
    def habilitar_botones(self, estado):
        """Habilita o deshabilita botones y cambia label de estado"""
        if estado:
            self.btn_crear.config(state='normal')
            self.btn_actualizar.config(state='normal')
            self.btn_eliminar.config(state='normal')
            self.label_estado.config(text="Conectado", foreground="green")
        else:
            self.btn_crear.config(state='disabled')
            self.btn_actualizar.config(state='disabled')
            self.btn_eliminar.config(state='disabled')
            self.label_estado.config(text="Desconectado", foreground="red")
    
    def crear_usuario(self):
        if not sio.connected:
            messagebox.showerror("Error", "No hay conexión con el servidor")
            return
        nombre = self.nombre_var.get().strip()
        email = self.email_var.get().strip()
        if not nombre or not email:
            messagebox.showwarning("Campos vacíos", "Ingresa nombre y email.")
            return
        sio.emit('crear_usuario', {'nombre': nombre, 'email': email})
        # Insertar en lista local (simplificado, sin ID real)
        self.lista_usuarios.insert(tk.END, f"{nombre} ({email})")
        self.nombre_var.set("")
        self.email_var.set("")
    
    def actualizar_usuario(self):
        if not sio.connected:
            messagebox.showerror("Error", "No hay conexión con el servidor")
            return
        if self.usuario_seleccionado_id is None:
            messagebox.showinfo("Seleccionar", "Selecciona un usuario de la lista.")
            return
        nombre = self.nombre_var.get().strip()
        email = self.email_var.get().strip()
        if not nombre or not email:
            messagebox.showwarning("Campos vacíos", "Ingresa nombre y email.")
            return
        sio.emit('actualizar_usuario', {
            'id': self.usuario_seleccionado_id,
            'nombre': nombre,
            'email': email
        })
        # Actualizar visualmente (simplificado: no actualizamos la lista)
        self.nombre_var.set("")
        self.email_var.set("")
        self.usuario_seleccionado_id = None
    
    def eliminar_usuario(self):
        if not sio.connected:
            messagebox.showerror("Error", "No hay conexión con el servidor")
            return
        if self.usuario_seleccionado_id is None:
            messagebox.showinfo("Seleccionar", "Selecciona un usuario de la lista.")
            return
        sio.emit('eliminar_usuario', {'id': self.usuario_seleccionado_id})
        # Eliminar de la lista local
        seleccion = self.lista_usuarios.curselection()
        if seleccion:
            self.lista_usuarios.delete(seleccion[0])
        self.usuario_seleccionado_id = None
    
    def seleccionar_usuario(self, event):
        seleccion = self.lista_usuarios.curselection()
        if seleccion:
            texto = self.lista_usuarios.get(seleccion[0])
            # Extraer nombre y email (formato: "nombre (email)")
            import re
            match = re.match(r"(.+)\s\((.+)\)", texto)
            if match:
                nombre, email = match.groups()
                self.nombre_var.set(nombre)
                self.email_var.set(email)
                self.usuario_seleccionado_id = seleccion[0] + 1  # ID ficticio (no recomendado pero para demo)
    
    def procesar_cola(self):
        while not log_queue.empty():
            log = log_queue.get()
            self.lista_logs.insert(tk.END, f"[{log['fecha'][:19]}] {log['accion']}: {log['detalle']}")
            self.lista_logs.see(tk.END)
        self.root.after(100, self.procesar_cola)

if __name__ == "__main__":
    root = tk.Tk()
    app = Aplicacion(root)
    root.mainloop()