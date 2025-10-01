from flask import Flask, request, render_template_string, redirect, url_for, session, jsonify, flash
import requests
import time
from threading import Thread, Event
import datetime
import os
import random
import string
import psutil
import json

app = Flask(__name__)
app.secret_key = os.urandom(24)

# --- Configuration ---
VALID_USERNAME = "Lucifer"
VALID_PASSWORD = "Lucifer"

# --- Global Variables ---
start_time = datetime.datetime.now()
active_users = set()
stop_events = {}
threads = {}
user_accounts = {}  # Simple in-memory storage for demo

# --- Background Images ---
background_images = [
    "/static/c2db27b0-9dd6-11f0-8a45-8f15d98f9dc9.jpg",  # Goku
    "/static/2353d19c3a21b405cdc0c35986199153.jpg",  # Red Hoodie
    "/static/ee3eca8923ea4714dfd76a18ba29558c.jpg",  # Purple Aura
    "/static/6566072d698ec8c6fb84220a7b944450.jpg",  # Grim Reaper
    "/static/ca122d8b3718d31db39a9159e8d2f5d6.jpg"   # Winged Angel
]

# --- HTML Templates ---

LOGIN_PAGE_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Login - Lucifer Tool</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { 
            background: linear-gradient(45deg, #000, #1a0033, #330066, #000);
            background-size: 400% 400%;
            animation: gradientShift 8s ease infinite;
            color: #fff; 
            display: flex; 
            align-items: center; 
            justify-content: center; 
            height: 100vh; 
            font-family: 'Arial', sans-serif;
        }
        
        @keyframes gradientShift {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }
        
        .login-container { 
            background: rgba(0, 0, 0, 0.8); 
            padding: 50px; 
            border-radius: 20px; 
            box-shadow: 0 0 30px rgba(255, 0, 255, 0.5), 0 0 60px rgba(0, 255, 255, 0.3); 
            text-align: center; 
            border: 2px solid rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
        }
        
        .welcome-text {
            font-size: 3rem;
            font-weight: bold;
            background: linear-gradient(45deg, #ff00ff, #00ffff, #ffff00, #ff0080);
            background-size: 400% 400%;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            animation: textGradient 3s ease infinite, pulse 2s ease-in-out infinite;
            text-shadow: 0 0 20px rgba(255, 0, 255, 0.5);
            margin-bottom: 10px;
        }
        
        @keyframes textGradient {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }
        
        @keyframes pulse {
            0% { transform: scale(1); }
            50% { transform: scale(1.05); }
            100% { transform: scale(1); }
        }
        
        .form-control { 
            background: rgba(255, 255, 255, 0.1); 
            border: 2px solid rgba(255, 255, 255, 0.2); 
            color: #fff; 
            border-radius: 10px;
            padding: 15px;
            margin-bottom: 20px;
            transition: all 0.3s ease;
        }
        
        .form-control:focus {
            background: rgba(255, 255, 255, 0.2);
            border-color: #ff00ff;
            box-shadow: 0 0 15px rgba(255, 0, 255, 0.5);
            color: #fff;
        }
        
        .btn-primary { 
            background: linear-gradient(45deg, #ff0080, #8000ff);
            border: none; 
            padding: 15px;
            border-radius: 10px;
            font-weight: bold;
            transition: all 0.3s ease;
        }
        
        .btn-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 20px rgba(255, 0, 128, 0.3);
        }
        
        .subtitle {
            color: #00ffff;
            font-size: 1.2rem;
            margin-bottom: 30px;
            text-shadow: 0 0 10px rgba(0, 255, 255, 0.5);
        }
    </style>
</head>
<body>
    <div class="login-container">
        <h1 class="welcome-text">WELCOME TO MY TOOL</h1>
        <p class="subtitle">Enter the realm of power</p>
        <form method="post">
            <div class="mb-3">
                <input type="text" name="username" class="form-control" placeholder="Username" required>
            </div>
            <div class="mb-3">
                <input type="password" name="password" class="form-control" placeholder="Password" required>
            </div>
            <button type="submit" class="btn btn-primary w-100">LOGIN</button>
            {% if error %}
                <p class="text-danger mt-3">{{ error }}</p>
            {% endif %}
        </form>
        <div class="mt-4">
            <a href="/register" style="color: #00ffff; text-decoration: none;">Create New Account</a>
        </div>
    </div>
</body>
</html>
"""

REGISTER_PAGE_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Create Account - Lucifer Tool</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { 
            background: linear-gradient(45deg, #000, #1a0033, #330066, #000);
            background-size: 400% 400%;
            animation: gradientShift 8s ease infinite;
            color: #fff; 
            display: flex; 
            align-items: center; 
            justify-content: center; 
            min-height: 100vh; 
            font-family: 'Arial', sans-serif;
        }
        
        @keyframes gradientShift {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }
        
        .register-container { 
            background: rgba(0, 0, 0, 0.8); 
            padding: 40px; 
            border-radius: 20px; 
            box-shadow: 0 0 30px rgba(255, 0, 255, 0.5); 
            text-align: center; 
            border: 2px solid rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
            margin: 20px;
        }
        
        .form-control { 
            background: rgba(255, 255, 255, 0.1); 
            border: 2px solid rgba(255, 255, 255, 0.2); 
            color: #fff; 
            border-radius: 10px;
            padding: 15px;
            margin-bottom: 15px;
        }
        
        .form-control:focus {
            background: rgba(255, 255, 255, 0.2);
            border-color: #ff00ff;
            box-shadow: 0 0 15px rgba(255, 0, 255, 0.5);
            color: #fff;
        }
        
        .btn-primary { 
            background: linear-gradient(45deg, #ff0080, #8000ff);
            border: none; 
            padding: 15px;
            border-radius: 10px;
            font-weight: bold;
        }
        
        h1 { 
            color: #ff00ff; 
            text-shadow: 0 0 20px #ff00ff; 
            margin-bottom: 30px;
        }
    </style>
</head>
<body>
    <div class="register-container">
        <h1>Create New Account</h1>
        <form method="post">
            <div class="mb-3">
                <input type="text" name="username" class="form-control" placeholder="Choose Username" required>
            </div>
            <div class="mb-3">
                <input type="email" name="email" class="form-control" placeholder="Email Address" required>
            </div>
            <div class="mb-3">
                <input type="password" name="password" class="form-control" placeholder="Choose Password" required>
            </div>
            <div class="mb-3">
                <input type="password" name="confirm_password" class="form-control" placeholder="Confirm Password" required>
            </div>
            <button type="submit" class="btn btn-primary w-100">CREATE ACCOUNT</button>
            {% if error %}
                <p class="text-danger mt-3">{{ error }}</p>
            {% endif %}
            {% if success %}
                <p class="text-success mt-3">{{ success }}</p>
            {% endif %}
        </form>
        <div class="mt-4">
            <a href="/login" style="color: #00ffff; text-decoration: none;">Back to Login</a>
        </div>
    </div>
</body>
</html>
"""

DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Lucifer Tool Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { 
            background-image: url('{{ background_image }}'); 
            background-size: cover; 
            background-attachment: fixed;
            color: white; 
            transition: background-image 2s ease-in-out;
            font-family: 'Arial', sans-serif;
        }
        
        .main-container { 
            background: rgba(0, 0, 0, 0.85); 
            padding: 20px; 
            border-radius: 15px; 
            margin-top: 20px; 
            border: 2px solid rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
        }
        
        .header { 
            text-align: center; 
            padding: 20px; 
            background: rgba(0,0,0,0.8); 
            border-radius: 15px;
            margin-bottom: 20px;
        }
        
        .goku-img { 
            width: 150px; 
            height: 150px;
            border-radius: 50%; 
            box-shadow: 0 0 30px #00ffff, 0 0 60px #ff00ff; 
            animation: pulse 3s infinite, rotate 10s linear infinite; 
            object-fit: cover;
            border: 3px solid rgba(255, 255, 255, 0.3);
        }
        
        @keyframes pulse {
            0% { transform: scale(1) rotate(0deg); box-shadow: 0 0 30px #00ffff, 0 0 60px #ff00ff; }
            50% { transform: scale(1.1) rotate(180deg); box-shadow: 0 0 40px #ff00ff, 0 0 80px #00ffff; }
            100% { transform: scale(1) rotate(360deg); box-shadow: 0 0 30px #00ffff, 0 0 60px #ff00ff; }
        }
        
        @keyframes rotate {
            from { filter: hue-rotate(0deg); }
            to { filter: hue-rotate(360deg); }
        }
        
        .status-bar { 
            display: flex; 
            justify-content: space-between; 
            align-items: center;
            padding: 15px; 
            background: rgba(0,0,0,0.9); 
            border-radius: 10px;
            margin-bottom: 10px;
            border: 1px solid rgba(255, 255, 255, 0.2);
        }
        
        .status-item {
            background: rgba(255, 255, 255, 0.1);
            padding: 8px 15px;
            border-radius: 20px;
            border: 1px solid rgba(255, 255, 255, 0.2);
        }
        
        .welcome-title {
            font-size: 2.5rem;
            font-weight: bold;
            background: linear-gradient(45deg, #ff00ff, #00ffff, #ffff00, #ff0080);
            background-size: 400% 400%;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            animation: textGradient 3s ease infinite;
            text-shadow: 0 0 20px rgba(255, 0, 255, 0.5);
        }
        
        @keyframes textGradient {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }
        
        .nav-tabs .nav-link {
            background: rgba(255, 255, 255, 0.1);
            border: 1px solid rgba(255, 255, 255, 0.2);
            color: #fff;
            margin-right: 5px;
            border-radius: 10px 10px 0 0;
        }
        
        .nav-tabs .nav-link.active {
            background: linear-gradient(45deg, #ff0080, #8000ff);
            border-color: #ff00ff;
            color: #fff;
        }
        
        .tab-content {
            background: rgba(0, 0, 0, 0.7);
            border-radius: 0 10px 10px 10px;
            border: 1px solid rgba(255, 255, 255, 0.2);
        }
        
        .form-control {
            background: rgba(255, 255, 255, 0.1);
            border: 1px solid rgba(255, 255, 255, 0.3);
            color: #fff;
            border-radius: 8px;
        }
        
        .form-control:focus {
            background: rgba(255, 255, 255, 0.2);
            border-color: #ff00ff;
            box-shadow: 0 0 10px rgba(255, 0, 255, 0.3);
            color: #fff;
        }
        
        .btn-primary {
            background: linear-gradient(45deg, #ff0080, #8000ff);
            border: none;
            border-radius: 8px;
            font-weight: bold;
        }
        
        .btn-success {
            background: linear-gradient(45deg, #00ff80, #0080ff);
            border: none;
            border-radius: 8px;
        }
        
        .btn-danger {
            background: linear-gradient(45deg, #ff4080, #ff0040);
            border: none;
            border-radius: 8px;
        }
        
        .system-stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-top: 20px;
        }
        
        .stat-card {
            background: rgba(255, 255, 255, 0.1);
            padding: 15px;
            border-radius: 10px;
            border: 1px solid rgba(255, 255, 255, 0.2);
            text-align: center;
        }
        
        .result-area {
            background: rgba(0, 0, 0, 0.8);
            border: 1px solid rgba(255, 255, 255, 0.3);
            border-radius: 8px;
            padding: 15px;
            margin-top: 15px;
            max-height: 300px;
            overflow-y: auto;
        }
    </style>
</head>
<body>
    <div class="status-bar">
        <div class="status-item">
            <i class="fas fa-clock"></i> <span id="real-time-clock"></span>
        </div>
        <div class="status-item">
            <i class="fas fa-server"></i> Uptime: <span id="uptime-counter"></span>
        </div>
        <div class="status-item">
            <i class="fas fa-users"></i> Active: <span id="active-users">{{ active_users_count }}</span>
        </div>
        <div class="status-item">
            <a href="/logout" class="btn btn-danger btn-sm">Logout</a>
        </div>
    </div>

    <div class="container">
        <div class="header">
            <img src="{{ background_images[0] }}" alt="Animated Character" class="goku-img">
            <h1 class="welcome-title">LUCIFER'S ALL-IN-ONE TOOL</h1>
            <p style="color: #00ffff; font-size: 1.2rem;">The Ultimate Facebook Automation Suite</p>
        </div>

        <div class="main-container">
            <!-- System Stats -->
            <div class="system-stats">
                <div class="stat-card">
                    <h5>CPU Usage</h5>
                    <span id="cpu-usage">{{ cpu_usage }}%</span>
                </div>
                <div class="stat-card">
                    <h5>Memory Usage</h5>
                    <span id="memory-usage">{{ memory_usage }}%</span>
                </div>
                <div class="stat-card">
                    <h5>Running Tasks</h5>
                    <span id="running-tasks">{{ running_tasks }}</span>
                </div>
                <div class="stat-card">
                    <h5>Total Users</h5>
                    <span>{{ total_users }}</span>
                </div>
            </div>

            <!-- Nav tabs -->
            <ul class="nav nav-tabs mt-4" id="myTab" role="tablist">
                <li class="nav-item" role="presentation">
                    <button class="nav-link active" id="token-checker-tab" data-bs-toggle="tab" data-bs-target="#token-checker" type="button" role="tab">Token Checker</button>
                </li>
                <li class="nav-item" role="presentation">
                    <button class="nav-link" id="post-viewer-tab" data-bs-toggle="tab" data-bs-target="#post-viewer" type="button" role="tab">Post Viewer</button>
                </li>
                <li class="nav-item" role="presentation">
                    <button class="nav-link" id="post-loader-tab" data-bs-toggle="tab" data-bs-target="#post-loader" type="button" role="tab">Post Loader</button>
                </li>
                <li class="nav-item" role="presentation">
                    <button class="nav-link" id="convo-loader-tab" data-bs-toggle="tab" data-bs-target="#convo-loader" type="button" role="tab">Convo Loader</button>
                </li>
                <li class="nav-item" role="presentation">
                    <button class="nav-link" id="group-uid-tab" data-bs-toggle="tab" data-bs-target="#group-uid" type="button" role="tab">Group UID</button>
                </li>
            </ul>

            <!-- Tab panes -->
            <div class="tab-content" id="myTabContent">
                <!-- Token Checker Tab -->
                <div class="tab-pane fade show active p-4" id="token-checker" role="tabpanel">
                    <h4><i class="fas fa-key"></i> Facebook Token Checker</h4>
                    <form id="tokenCheckerForm">
                        <div class="mb-3">
                            <label class="form-label">Access Token:</label>
                            <input type="text" class="form-control" id="tokenInput" placeholder="Enter Facebook Access Token" required>
                        </div>
                        <button type="submit" class="btn btn-primary">Check Token</button>
                    </form>
                    <div id="tokenResult" class="result-area" style="display: none;"></div>
                </div>

                <!-- Post Viewer Tab -->
                <div class="tab-pane fade p-4" id="post-viewer" role="tabpanel">
                    <h4><i class="fas fa-eye"></i> Facebook Post Viewer</h4>
                    <form id="postViewerForm">
                        <div class="mb-3">
                            <label class="form-label">Access Token:</label>
                            <input type="text" class="form-control" id="postViewerToken" placeholder="Enter Facebook Access Token" required>
                        </div>
                        <button type="submit" class="btn btn-primary">Load Posts</button>
                    </form>
                    <div id="postViewerResult" class="result-area" style="display: none;"></div>
                </div>

                <!-- Post Loader Tab -->
                <div class="tab-pane fade p-4" id="post-loader" role="tabpanel">
                    <h4><i class="fas fa-comments"></i> Post Comment Loader</h4>
                    <form id="postLoaderForm" enctype="multipart/form-data">
                        <div class="row">
                            <div class="col-md-6">
                                <div class="mb-3">
                                    <label class="form-label">Post ID:</label>
                                    <input type="text" class="form-control" name="postId" placeholder="Enter Facebook Post ID" required>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Hater Name:</label>
                                    <input type="text" class="form-control" name="haterName" placeholder="Enter name prefix" required>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Method:</label>
                                    <select class="form-control" name="method" required>
                                        <option value="token">Token</option>
                                        <option value="cookies">Cookies</option>
                                    </select>
                                </div>
                            </div>
                            <div class="col-md-6">
                                <div class="mb-3">
                                    <label class="form-label">Speed (seconds):</label>
                                    <input type="number" class="form-control" name="speed" min="20" value="30" required>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Tokens/Cookies File:</label>
                                    <input type="file" class="form-control" name="credentialsFile" accept=".txt" required>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Comments File:</label>
                                    <input type="file" class="form-control" name="commentsFile" accept=".txt" required>
                                </div>
                            </div>
                        </div>
                        <button type="submit" class="btn btn-success">Start Post Loading</button>
                    </form>
                    <div id="postLoaderResult" class="result-area" style="display: none;"></div>
                </div>

                <!-- Convo Loader Tab -->
                <div class="tab-pane fade p-4" id="convo-loader" role="tabpanel">
                    <h4><i class="fas fa-envelope"></i> Conversation Loader</h4>
                    <form id="convoLoaderForm" enctype="multipart/form-data">
                        <div class="row">
                            <div class="col-md-6">
                                <div class="mb-3">
                                    <label class="form-label">Token Option:</label>
                                    <select class="form-control" name="tokenOption" onchange="toggleConvoTokenInput()" required>
                                        <option value="single">Single Token</option>
                                        <option value="multiple">Token File</option>
                                    </select>
                                </div>
                                <div class="mb-3" id="singleConvoTokenInput">
                                    <label class="form-label">Single Token:</label>
                                    <input type="text" class="form-control" name="singleToken" placeholder="Enter single token">
                                </div>
                                <div class="mb-3" id="convoTokenFileInput" style="display: none;">
                                    <label class="form-label">Token File:</label>
                                    <input type="file" class="form-control" name="tokenFile" accept=".txt">
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Conversation UID:</label>
                                    <input type="text" class="form-control" name="convoId" placeholder="Enter conversation/inbox UID" required>
                                </div>
                            </div>
                            <div class="col-md-6">
                                <div class="mb-3">
                                    <label class="form-label">Hater Name:</label>
                                    <input type="text" class="form-control" name="haterName" placeholder="Enter name prefix" required>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Speed (seconds):</label>
                                    <input type="number" class="form-control" name="speed" min="1" value="5" required>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Messages File:</label>
                                    <input type="file" class="form-control" name="messagesFile" accept=".txt" required>
                                </div>
                            </div>
                        </div>
                        <div class="d-flex gap-2">
                            <button type="submit" class="btn btn-success">Start Convo Loading</button>
                            <button type="button" class="btn btn-danger" onclick="stopConvoTask()">Stop Task</button>
                        </div>
                    </form>
                    <div id="convoLoaderResult" class="result-area" style="display: none;"></div>
                </div>

                <!-- Group UID Tab -->
                <div class="tab-pane fade p-4" id="group-uid" role="tabpanel">
                    <h4><i class="fas fa-users"></i> Group UID Fetcher</h4>
                    <form id="groupUidForm">
                        <div class="mb-3">
                            <label class="form-label">Access Token:</label>
                            <input type="text" class="form-control" name="token" placeholder="Enter Facebook Access Token" required>
                        </div>
                        <button type="submit" class="btn btn-primary">Fetch Groups</button>
                    </form>
                    <div id="groupUidResult" class="result-area" style="display: none;"></div>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script src="https://kit.fontawesome.com/your-fontawesome-kit.js" crossorigin="anonymous"></script>
    <script>
        // Real-time Clock
        function updateClock() {
            const now = new Date();
            document.getElementById('real-time-clock').innerText = now.toLocaleString();
        }
        setInterval(updateClock, 1000);
        updateClock();

        // Uptime Counter
        const startTime = new Date('{{ start_time_iso }}');
        function updateUptime() {
            const now = new Date();
            const diff = now - startTime;
            const d = Math.floor(diff / (1000 * 60 * 60 * 24));
            const h = Math.floor((diff % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
            const m = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
            const s = Math.floor((diff % (1000 * 60)) / 1000);
            document.getElementById('uptime-counter').innerText = `${d}d ${h}h ${m}m ${s}s`;
        }
        setInterval(updateUptime, 1000);
        updateUptime();
        
        // Background Changer
        const backgrounds = {{ background_images|tojson }};
        let currentBgIndex = 0;
        function changeBackground() {
            currentBgIndex = (currentBgIndex + 1) % backgrounds.length;
            document.body.style.backgroundImage = `url(${backgrounds[currentBgIndex]})`;
        }
        setInterval(changeBackground, 8000);
        
        // System Stats Update
        function updateSystemStats() {
            fetch('/api/system-stats')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('cpu-usage').innerText = data.cpu_usage + '%';
                    document.getElementById('memory-usage').innerText = data.memory_usage + '%';
                    document.getElementById('running-tasks').innerText = data.running_tasks;
                    document.getElementById('active-users').innerText = data.active_users;
                });
        }
        setInterval(updateSystemStats, 5000);
        
        // Token Checker Form
        document.getElementById('tokenCheckerForm').addEventListener('submit', function(e) {
            e.preventDefault();
            const token = document.getElementById('tokenInput').value;
            const resultDiv = document.getElementById('tokenResult');
            
            resultDiv.style.display = 'block';
            resultDiv.innerHTML = '<div class="text-info">Checking token...</div>';
            
            fetch('/api/check-token', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({token: token})
            })
            .then(response => response.json())
            .then(data => {
                if (data.valid) {
                    resultDiv.innerHTML = `
                        <div class="text-success">✅ Token is valid!</div>
                        <div><strong>Name:</strong> ${data.name}</div>
                        <div><strong>ID:</strong> ${data.id}</div>
                    `;
                } else {
                    resultDiv.innerHTML = `<div class="text-danger">❌ Token is invalid: ${data.error}</div>`;
                }
            });
        });
        
        // Post Viewer Form
        document.getElementById('postViewerForm').addEventListener('submit', function(e) {
            e.preventDefault();
            const token = document.getElementById('postViewerToken').value;
            const resultDiv = document.getElementById('postViewerResult');
            
            resultDiv.style.display = 'block';
            resultDiv.innerHTML = '<div class="text-info">Loading posts...</div>';
            
            fetch('/api/get-posts', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({token: token})
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    let html = '<div class="text-success">✅ Posts loaded successfully!</div>';
                    data.posts.forEach(post => {
                        html += `
                            <div class="border-bottom py-2">
                                <strong>Post ID:</strong> ${post.id}<br>
                                <strong>Message:</strong> ${post.message || 'No message'}<br>
                                <strong>Created:</strong> ${post.created_time}
                            </div>
                        `;
                    });
                    resultDiv.innerHTML = html;
                } else {
                    resultDiv.innerHTML = `<div class="text-danger">❌ Error: ${data.error}</div>`;
                }
            });
        });
        
        // Group UID Form
        document.getElementById('groupUidForm').addEventListener('submit', function(e) {
            e.preventDefault();
            const formData = new FormData(this);
            const resultDiv = document.getElementById('groupUidResult');
            
            resultDiv.style.display = 'block';
            resultDiv.innerHTML = '<div class="text-info">Fetching groups...</div>';
            
            fetch('/api/fetch-groups', {
                method: 'POST',
                body: formData
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    let html = '<div class="text-success">✅ Groups found!</div><table class="table table-dark table-sm mt-2"><thead><tr><th>Group Name</th><th>Group UID</th></tr></thead><tbody>';
                    data.groups.forEach(group => {
                        html += `<tr><td>${group.name}</td><td>${group.id}</td></tr>`;
                    });
                    html += '</tbody></table>';
                    resultDiv.innerHTML = html;
                } else {
                    resultDiv.innerHTML = `<div class="text-danger">❌ Error: ${data.error}</div>`;
                }
            });
        });
        
        // Toggle Convo Token Input
        function toggleConvoTokenInput() {
            const tokenOption = document.querySelector('select[name="tokenOption"]').value;
            if (tokenOption === 'single') {
                document.getElementById('singleConvoTokenInput').style.display = 'block';
                document.getElementById('convoTokenFileInput').style.display = 'none';
            } else {
                document.getElementById('singleConvoTokenInput').style.display = 'none';
                document.getElementById('convoTokenFileInput').style.display = 'block';
            }
        }
        
        // Stop Convo Task
        function stopConvoTask() {
            const taskId = prompt('Enter Task ID to stop:');
            if (taskId) {
                fetch('/api/stop-task', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({task_id: taskId})
                })
                .then(response => response.json())
                .then(data => {
                    alert(data.message);
                });
            }
        }
    </script>
</body>
</html>
"""

# --- Helper Functions ---

def get_system_stats():
    """Get current system statistics"""
    cpu_usage = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()
    return {
        'cpu_usage': round(cpu_usage, 1),
        'memory_usage': round(memory.percent, 1),
        'running_tasks': len(threads),
        'active_users': len(active_users)
    }

def send_messages_thread(access_tokens, thread_id, mn, time_interval, messages, task_id):
    """Thread function for sending messages"""
    stop_event = stop_events[task_id]
    while not stop_event.is_set():
        for message1 in messages:
            if stop_event.is_set():
                break
            for access_token in access_tokens:
                if stop_event.is_set():
                    break
                api_url = f'https://graph.facebook.com/v15.0/t_{thread_id}/'
                message = str(mn) + ' ' + message1
                parameters = {'access_token': access_token, 'message': message}
                
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Linux; Android 11; TECNO CE7j) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/101.0.4951.40 Mobile Safari/537.36'
                }
                
                try:
                    response = requests.post(api_url, data=parameters, headers=headers)
                    if response.status_code == 200:
                        print(f"Message Sent Successfully From token {access_token}: {message}")
                    else:
                        print(f"Message Sent Failed From token {access_token}: {message}")
                except Exception as e:
                    print(f"Error sending message: {e}")
                
                time.sleep(time_interval)

# --- Routes ---

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        
        # Check main admin account
        if username == VALID_USERNAME and password == VALID_PASSWORD:
            session["logged_in"] = True
            session["username"] = username
            session["is_admin"] = True
            active_users.add(username)
            return redirect(url_for("dashboard"))
        
        # Check user accounts
        elif username in user_accounts and user_accounts[username]["password"] == password:
            session["logged_in"] = True
            session["username"] = username
            session["is_admin"] = False
            active_users.add(username)
            return redirect(url_for("dashboard"))
        else:
            error = "Invalid username or password. Please try again."
    
    return render_template_string(LOGIN_PAGE_HTML, error=error)

@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    success = None
    
    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        
        if password != confirm_password:
            error = "Passwords do not match!"
        elif username in user_accounts or username == VALID_USERNAME:
            error = "Username already exists!"
        elif len(password) < 6:
            error = "Password must be at least 6 characters long!"
        else:
            user_accounts[username] = {
                "email": email,
                "password": password,
                "created_at": datetime.datetime.now().isoformat()
            }
            success = "Account created successfully! You can now login."
    
    return render_template_string(REGISTER_PAGE_HTML, error=error, success=success)

@app.route("/logout")
def logout():
    username = session.get("username")
    if username and username in active_users:
        active_users.remove(username)
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
def dashboard():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    
    # Select initial background image
    import random
    initial_bg = random.choice(background_images)
    
    stats = get_system_stats()
    
    return render_template_string(
        DASHBOARD_HTML, 
        start_time_iso=start_time.isoformat(),
        background_image=initial_bg,
        background_images=background_images,
        active_users_count=len(active_users),
        cpu_usage=stats['cpu_usage'],
        memory_usage=stats['memory_usage'],
        running_tasks=stats['running_tasks'],
        total_users=len(user_accounts) + 1  # +1 for admin
    )

# --- API Routes ---

@app.route("/api/system-stats")
def api_system_stats():
    if not session.get("logged_in"):
        return jsonify({"error": "Not authenticated"}), 401
    
    stats = get_system_stats()
    return jsonify(stats)

@app.route("/api/check-token", methods=["POST"])
def api_check_token():
    if not session.get("logged_in"):
        return jsonify({"error": "Not authenticated"}), 401
    
    data = request.get_json()
    token = data.get("token")
    
    try:
        url = f"https://graph.facebook.com/v15.0/me?access_token={token}"
        response = requests.get(url)
        result = response.json()
        
        if "error" in result:
            return jsonify({"valid": False, "error": result["error"]["message"]})
        else:
            return jsonify({
                "valid": True,
                "name": result.get("name", "Unknown"),
                "id": result.get("id", "Unknown")
            })
    except Exception as e:
        return jsonify({"valid": False, "error": str(e)})

@app.route("/api/get-posts", methods=["POST"])
def api_get_posts():
    if not session.get("logged_in"):
        return jsonify({"error": "Not authenticated"}), 401
    
    data = request.get_json()
    token = data.get("token")
    
    try:
        url = f"https://graph.facebook.com/v15.0/me/posts?fields=id,message,created_time&limit=10&access_token={token}"
        response = requests.get(url)
        result = response.json()
        
        if "error" in result:
            return jsonify({"success": False, "error": result["error"]["message"]})
        else:
            return jsonify({"success": True, "posts": result.get("data", [])})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/api/fetch-groups", methods=["POST"])
def api_fetch_groups():
    if not session.get("logged_in"):
        return jsonify({"error": "Not authenticated"}), 401
    
    token = request.form.get("token")
    
    try:
        url = f"https://graph.facebook.com/v15.0/me/conversations?fields=id,name&access_token={token}"
        response = requests.get(url)
        result = response.json()
        
        if "error" in result:
            return jsonify({"success": False, "error": result["error"]["message"]})
        else:
            return jsonify({"success": True, "groups": result.get("data", [])})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route("/api/stop-task", methods=["POST"])
def api_stop_task():
    if not session.get("logged_in"):
        return jsonify({"error": "Not authenticated"}), 401
    
    data = request.get_json()
    task_id = data.get("task_id")
    
    if task_id in stop_events:
        stop_events[task_id].set()
        return jsonify({"message": f"Task {task_id} has been stopped."})
    else:
        return jsonify({"message": f"No task found with ID {task_id}."})

# --- Static File Serving ---
@app.route('/static/<filename>')
def static_files(filename):
    return app.send_static_file(filename)

if __name__ == "__main__":
    # Create static directory and copy images
    os.makedirs('static', exist_ok=True)
    
    # Update background_images to use local paths
    background_images = [
        "/static/c2db27b0-9dd6-11f0-8a45-8f15d98f9dc9.jpg",
        "/static/2353d19c3a21b405cdc0c35986199153.jpg", 
        "/static/ee3eca8923ea4714dfd76a18ba29558c.jpg",
        "/static/6566072d698ec8c6fb84220a7b944450.jpg",
        "/static/ca122d8b3718d31db39a9159e8d2f5d6.jpg"
    ]
    
    app.run(host="0.0.0.0", port=5000, debug=False)
