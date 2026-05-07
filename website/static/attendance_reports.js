// ===============================
// TABLE SWITCHING
// ===============================

function showTable(id) {
  document.querySelectorAll('.status-table')
    .forEach(t => t.classList.remove('active'));

  const selected = document.getElementById(id);
  if (selected) {
    selected.classList.add('active');
  }
}

document.addEventListener("DOMContentLoaded", function () {

  const statusButtons = document.querySelectorAll(".status-btn");

  statusButtons.forEach(btn => {
    btn.addEventListener("click", function () {

      // Remove active from all buttons
      statusButtons.forEach(b => b.classList.remove("active"));

      // Add active to clicked one
      this.classList.add("active");

      const status = this.dataset.status;
      showTable("table-" + status);
    });
  });

});
// ===============================
// CHANGE BUTTON + MODAL
// ===============================

document.addEventListener("DOMContentLoaded", function () {

  const modal = document.getElementById('editStatusModal');
  const modalStudentName = document.getElementById('modalStudentName');
  const modalStudentDate = document.getElementById('modalStudentDate');
  let currentRow = null;

  // Open modal when Change button is clicked
  document.addEventListener('click', function (e) {
    const editBtn = e.target.closest('.edit-status');
    if (!editBtn) return;

    currentRow = editBtn.closest('tr');
    const name = currentRow.querySelector('.student-name').textContent.trim();
    const date = currentRow.dataset.date;
    const currentStatus = currentRow.dataset.status;

    modalStudentName.textContent = name;
    modalStudentDate.textContent = date;

    // Pre-select current status
    const radio = document.querySelector(`input[name="newStatus"][value="${currentStatus}"]`);
    if (radio) radio.checked = true;

    modal.classList.add('active');
  });

  // Close modal
  document.querySelector('.modal-close').addEventListener('click', () => modal.classList.remove('active'));
  document.querySelector('.btn-cancel').addEventListener('click', () => modal.classList.remove('active'));
  modal.addEventListener('click', e => { if (e.target === modal) modal.classList.remove('active'); });

  // Save changes
  document.querySelector('.btn-save').addEventListener('click', async function () {
    const selected = document.querySelector('input[name="newStatus"]:checked');
    if (!selected || !currentRow) return;

    const newStatus = selected.value;
    const studentId = currentRow.dataset.studentId;
    const date = currentRow.dataset.date;

    try {
      const res = await fetch('/admin/update-attendance', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          student_id: Number(studentId),
          status: newStatus,
          date: date
        })
      });

      const data = await res.json();
      if (data.success) {
        location.reload();
      } else {
        alert('Failed to update: ' + (data.message || 'Unknown error'));
      }

    } catch (err) {
      console.error('Error updating attendance:', err);
      alert('Network error. Please try again.');
    }

    modal.classList.remove('active');
  });

});

// ===============================
// EDIT / SAVE ATTENDANCE
// ===============================

let editMode = false;

document.addEventListener("DOMContentLoaded", function () {

  const editBtn = document.getElementById('editToggleBtn');
  if (!editBtn) return;

  editBtn.addEventListener('click', async function () {

    const btn = this;
    const rows = document.querySelectorAll('#attendanceTable tr');

    // ===============================
    // ENTER EDIT MODE
    // ===============================
    if (!editMode) {

      rows.forEach(row => {

        const status = row.dataset.status;
        const cell = row.querySelector('.status-cell');
        if (!cell) return;

        cell.innerHTML = `
          <select class="form-control form-control-sm status-select">
            <option value="present">Present</option>
            <option value="late">Late</option>
            <option value="absent">Absent</option>
          </select>
        `;

        cell.querySelector('select').value = status;
      });

      btn.textContent = 'Save';
      btn.classList.remove('btn-outline-primary');
      btn.classList.add('btn-success');

      editMode = true;
      return;
    }

    // ===============================
    // SAVE MODE
    // ===============================

    btn.disabled = true;
    btn.textContent = 'Saving...';

    for (const row of rows) {

      const select = row.querySelector('.status-select');
      if (!select) continue;

      const newStatus = select.value;
      const studentId = row.dataset.studentId;
      const date = row.dataset.date;

      try {
        await fetch('/admin/update-attendance', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            student_id: Number(studentId),
            status: newStatus,
            date: date
          })
        });

      } catch (error) {
        console.error("Failed to update attendance:", error);
      }

      // Update row dataset
      row.dataset.status = newStatus;

      // Update row color
      row.classList.remove('table-success', 'table-warning', 'table-danger');

      row.classList.add(
        newStatus === 'present' ? 'table-success' :
        newStatus === 'late' ? 'table-warning' :
        'table-danger'
      );

      // Update cell text
      row.querySelector('.status-cell').textContent =
        newStatus.charAt(0).toUpperCase() + newStatus.slice(1);
    }

    btn.textContent = 'Edit';
    btn.classList.remove('btn-success');
    btn.classList.add('btn-outline-primary');
    btn.disabled = false;

    editMode = false;
  });

});

document.addEventListener("DOMContentLoaded", function () {
  const params = new URLSearchParams(window.location.search);
  const isWeekly = params.get("week") === "true";

  const dailyBtn = document.querySelector(".daily-btn");
  const weeklyBtn = document.querySelector(".weekly-btn");

  if (isWeekly) {
    weeklyBtn.classList.add("active");
    dailyBtn.classList.remove("active");
  } else {
    dailyBtn.classList.add("active");
    weeklyBtn.classList.remove("active");
  }
});

