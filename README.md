# MeetNote

Live meeting transcription, summary, PDF and email.

## Run locally
    python -m venv venv && source venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env      # edit SMTP values
    uvicorn app.main:app --reload
Open http://localhost:8000

## Docker
    docker build -t meetnote:latest .
    docker run -p 8000:8000 --env-file .env meetnote:latest

## Minikube
    minikube start --memory=4096 --cpus=2
    eval $(minikube docker-env)
    docker build -t meetnote:latest .
    # edit k8s/secret.yaml with your SMTP details
    kubectl apply -f k8s/
    kubectl rollout status deployment/meetnote
    kubectl port-forward svc/meetnote 8000:80
Open http://localhost:8000

Use port-forward (not the minikube IP): browsers only allow the microphone on localhost or HTTPS.

## Gmail
Use an App Password (Google Account > Security > 2-Step Verification > App passwords).
