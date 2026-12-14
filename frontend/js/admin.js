/* Admin dashboard logic */
const adminUser = requireLogin("admin");
if (adminUser) {
  document.getElementById("welcome").textContent = `Admin: ${adminUser.name}`;
  loadAdminRooms();
  loadGuests();
  loadAllReservations();
}

document.getElementById("roomForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = document.getElementById("roomMsg");
  try {
    await api("/admin/rooms", {
      method: "POST",
      body: {
        room_number: document.getElementById("r_number").value.trim(),
        room_type: document.getElementById("r_type").value.trim(),
        price_per_night: Number(document.getElementById("r_price").value),
        capacity: Number(document.getElementById("r_capacity").value),
        status: document.getElementById("r_status").value,
      },
    });
    msg.textContent = "Room added";
    msg.style.color = "#27ae60";
    e.target.reset();
    loadAdminRooms();
  } catch (err) {
    msg.textContent = err.message;
    msg.style.color = "#c0392b";
  }
});

async function loadAdminRooms() {
  const rooms = await api("/rooms");
  const tbody = document.querySelector("#adminRoomTable tbody");
  tbody.innerHTML = "";
  rooms.forEach((r) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${r.room_number}</td><td>${r.room_type}</td>
      <td>$${Number(r.price_per_night).toFixed(2)}</td><td>${r.capacity}</td>
      <td>${r.status}${r.has_active_booking ? " (booked)" : ""}</td>
      <td><button class="btn small danger" onclick="deleteRoom(${r.id})">Delete</button></td>`;
    tbody.appendChild(tr);
  });
}

async function deleteRoom(id) {
  if (!confirm("Delete this room?")) return;
  try {
    await api(`/admin/rooms/${id}`, { method: "DELETE" });
    loadAdminRooms();
  } catch (err) {
    alert(err.message);
  }
}

async function loadGuests() {
  const guests = await api("/admin/guests");
  const tbody = document.querySelector("#guestTable tbody");
  tbody.innerHTML = "";
  guests.forEach((g) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td>${g.full_name}</td><td>${g.email}</td><td>${g.phone || "-"}</td>`;
    tbody.appendChild(tr);
  });
}

async function loadAllReservations() {
  const reservations = await api("/admin/reservations");
  const tbody = document.querySelector("#allResTable tbody");
  tbody.innerHTML = "";
  reservations.forEach((v) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td>${v.full_name} (${v.email})</td>
      <td>${v.room_number} - ${v.room_type}</td>
      <td>${v.check_in}</td><td>${v.check_out}</td>
      <td>${v.nights}</td><td>$${Number(v.total_price).toFixed(2)}</td>
      <td>${v.status}</td>`;
    tbody.appendChild(tr);
  });
}
