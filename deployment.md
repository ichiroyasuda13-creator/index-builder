# Deployment Guide

This guide explains how to deploy your **Custom Index Builder** application.

## Option 1: Streamlit Community Cloud (Easiest & Free)

Best for personal projects and sharing with friends.

1. **Push to GitHub**:
    * Initialize a git repo if you haven't: `git init`, `git add .`, `git commit -m "Initial commit"`.
    * Push your code to a new public GitHub repository.
2. **Sign up**: Go to [share.streamlit.io](https://share.streamlit.io/).
3. **Deploy**:
    * Click "New app".
    * Select your repository.
    * Set **Main file path** to `src/app.py`.
    * Click "Deploy!".

## Option 2: Docker (Flexible)

Best for deploying on AWS App Runner, Google Cloud Run, Azure Container Apps, or your own server.

1. **Build the Image**:

    ```bash
    docker build -t index-builder .
    ```

2. **Run Locally** (to test):

    ```bash
    docker run -p 8501:8501 index-builder
    ```

3. **Deploy**:
    * Push this image to a registry (Docker Hub, ECR, GCR).
    * Deploy using your cloud provider's container service.
