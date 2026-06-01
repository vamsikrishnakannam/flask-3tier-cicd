window.onload = function () {
    fetchStudents();
};

function fetchStudents() {
    const user_id = localStorage.getItem("user_id");

    fetch(`/api/students/${user_id}`)
        .then(res => res.json())
        .then(data => {
            const tableBody = document.querySelector("#studentTable tbody");

            if (data.data.length === 0) {
                document.getElementById("msg").innerText = "No data available";
                return;
            }

            tableBody.innerHTML = "";

            data.data.forEach(student => {
                const row = `
                    <tr>
                        <td>${student.name}</td>
                        <td>${student.age}</td>
                        <td>${student.course}</td>
                    </tr>
                `;
                tableBody.innerHTML += row;
            });
        })
        .catch(err => {
            console.error(err);
        });
}
function addStudent() {
    const user_id = localStorage.getItem("user_id");  // 👈 IMPORTANT

    const name = document.getElementById("name").value;
    const age = document.getElementById("age").value;
    const course = document.getElementById("course").value;

    console.log("user_id:", user_id);  // 👈 debug

    fetch('/api/students', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            name: name,
            age: age,
            course: course,
            user_id: user_id   // 👈 MUST send this
        })
    })
    .then(res => res.json())
    .then(data => {
        alert(data.message);
        fetchStudents();
    });
}