function register() {
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;

    fetch('/api/register', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ username, password })
    })
    .then(response => response.json())
    .then(data => {
        document.getElementById('msg').innerText = data.message;

        if (data.message === "User created successfully") {
            window.location.href = "login.html";
        }
    })
    .catch(error => {
        console.error('Error:', error);
    });
}