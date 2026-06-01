function login() {
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;

    fetch('/api/login', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ username, password })
    })
    .then(response => response.json())
    .then(data => {
        document.getElementById('msg').innerText = data.message;

        if (data.user_id) {
        localStorage.setItem("user_id", data.user_id);  // 👈 store
        window.location.href = "dashboard.html";
}
    })
    .catch(error => {
        console.error('Error:', error);
    });
}