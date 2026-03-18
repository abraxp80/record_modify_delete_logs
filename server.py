# server.py
import asyncio
from aiohttp import web
import socketio
from database import SessionLocal, init_db
from models import Usuario, Log

# Inicializar base de datos (crea tablas)
init_db()

sio = socketio.AsyncServer(cors_allowed_origins='*')
app = web.Application()
sio.attach(app)

# ---------- Eventos Socket.IO ----------
@sio.event
async def connect(sid, environ):
    print(f"Cliente conectado: {sid}")

@sio.event
async def disconnect(sid, reason):
    print(f"Cliente {sid} desconectado")

@sio.on('crear_usuario')
async def crear_usuario(sid, data):
    db = SessionLocal()
    try:
        usuario = Usuario(nombre=data['nombre'], email=data['email'])
        db.add(usuario)
        db.commit()
        db.refresh(usuario)
        
        log = Log(
            usuario_id=usuario.id,
            accion='CREAR',
            detalle=f"Usuario {usuario.nombre} ({usuario.email}) creado."
        )
        db.add(log)
        db.commit()
        
        await sio.emit('nuevo_log', {
            'id': log.id,
            'usuario_id': log.usuario_id,
            'accion': log.accion,
            'detalle': log.detalle,
            'fecha': log.fecha.isoformat()
        })
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()

@sio.on('actualizar_usuario')
async def actualizar_usuario(sid, data):
    db = SessionLocal()
    try:
        usuario = db.query(Usuario).get(data['id'])
        if usuario:
            usuario.nombre = data['nombre']
            usuario.email = data['email']
            db.commit()
            
            log = Log(
                usuario_id=usuario.id,
                accion='ACTUALIZAR',
                detalle=f"Usuario {usuario.nombre} actualizado."
            )
            db.add(log)
            db.commit()
            
            await sio.emit('nuevo_log', {
                'id': log.id,
                'usuario_id': log.usuario_id,
                'accion': log.accion,
                'detalle': log.detalle,
                'fecha': log.fecha.isoformat()
            })
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()

@sio.on('eliminar_usuario')
async def eliminar_usuario(sid, data):
    db = SessionLocal()
    try:
        usuario = db.query(Usuario).get(data['id'])
        if usuario:
            nombre = usuario.nombre
            email = usuario.email
            uid = usuario.id
            
            log = Log(
                usuario_id=uid,
                accion='ELIMINAR',
                detalle=f"Usuario {nombre} ({email}) eliminado."
            )
            db.add(log)
            db.delete(usuario)
            db.commit()
            
            await sio.emit('nuevo_log', {
                'id': log.id,
                'usuario_id': log.usuario_id,
                'accion': log.accion,
                'detalle': log.detalle,
                'fecha': log.fecha.isoformat()
            })
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()

# ---------- Arrancar servidor ----------
if __name__ == '__main__':
    web.run_app(app, host='localhost', port=8081)