from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from database import SessionLocal, engine
import models, schemas, auth
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi import Security
from jose import jwt, JWTError

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# -------- AUTH --------

@app.post("/register")
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    try:
        hashed = auth.hash_password(user.password)
        new_user = models.User(username=user.username, password=hashed)

        db.add(new_user)
        db.commit()

        return {"msg": "User criado"}

    except Exception as e:
        db.rollback()
        print("ERRO REAL:", e)  # 👈 isso aqui
        raise HTTPException(status_code=400, detail="Erro ao criar usuário")
    
    
@app.post("/login")
def login(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.username == user.username).first()
    
    if not db_user or not auth.verify_password(user.password, db_user.password):
        raise HTTPException(status_code=400, detail="Credenciais inválidas")

    token = auth.create_token({"sub": db_user.username})
    return {"access_token": token}

# -------- PROTEÇÃO --------


security = HTTPBearer()

def get_current_user(credentials: HTTPAuthorizationCredentials = Security(security), db: Session = Depends(get_db)):
    token = credentials.credentials

    try:
        payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        username = payload.get("sub")

        user = db.query(models.User).filter(models.User.username == username).first()

        if not user:
            raise HTTPException(status_code=401, detail="Usuário não encontrado")

        return user

    except JWTError:
        raise HTTPException(status_code=401, detail="Token inválido")

# -------- TASKS --------

@app.post("/tasks", response_model=schemas.TaskResponse)
def create_task(task: schemas.TaskCreate, user = Depends(get_current_user), db: Session = Depends(get_db)):

    new_task = models.Task(
        title=task.title,
        description=task.description,
        priority=task.priority,
        owner_id=user.id
    )

    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task

@app.get("/tasks", response_model=list[schemas.TaskResponse])
def list_tasks(status: str = None, user = Depends(get_current_user), db: Session = Depends(get_db)):

    query = db.query(models.Task).filter(models.Task.owner_id == user.id)

    if status == "pendente":
        query = query.filter(models.Task.completed == False)
    elif status == "concluida":
        query = query.filter(models.Task.completed == True)

    return query.all()

@app.put("/tasks/{task_id}", response_model=schemas.TaskResponse)
def update_task(task_id: int, task: schemas.TaskUpdate, user = Depends(get_current_user), db: Session = Depends(get_db)):

    db_task = db.query(models.Task).filter(models.Task.id == task_id, models.Task.owner_id == user.id).first()

    if not db_task:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")

    for key, value in task.dict(exclude_unset=True).items():
        setattr(db_task, key, value)

    db.commit()
    db.refresh(db_task)
    return db_task

@app.delete("/tasks/{task_id}")
def delete_task(task_id: int, user = Depends(get_current_user), db: Session = Depends(get_db)):

    db_task = db.query(models.Task).filter(models.Task.id == task_id, models.Task.owner_id == user.id).first()

    if not db_task:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")

    db.delete(db_task)
    db.commit()
    return {"detail": "Tarefa deletada com sucesso"}