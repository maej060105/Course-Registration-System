/* Guest dashboard logic */
const user = requireLogin("guest");
if (user) {
  document.getElementById("welcome").textContent = `Guest: ${user.name}`;
  loadRooms();
  loadMyReservations();
}

async function loadRooms() {
  const rooms = await api("/rooms");
  const tbody = document.querySelector("#roomTable tbody");
  tbody.innerHTML = "";
  rooms.forEach((r) => {
    const tr = document.createElement("tr");
    const busy = r.status !== "available";
    tr.innerHTML = `
      <td>${r.room_number}</td><td>${r.room_type}</td>
      <td>$${Number(r.price_per_night).toFixed(2)}</td><td>${r.capacity}</td>
      <td>${busy ? "maintenance" : "available"}</td>
      <td>${busy ? "-" : `<button class="btn small" onclick="openBooking(${r.id})">Book</button>`}</td>`;
    tbody.appendChild(tr);
  });
}

function openBooking(roomId) {
  const checkIn = prompt("Check-in date (YYYY-MM-DD):");
  if (!checkIn) return;
  const checkOut = prompt("Check-out date (YYYY-MM-DD):");
  if (!checkOut) return;
  bookRoom(roomId, checkIn, checkOut);
}

async function bookRoom(roomId, checkIn, checkOut) {
  try {
    const res = await api("/reservations", {
      method: "POST",
      body: { room_id: roomId, check_in: checkIn, check_out: checkOut },
    });
    alert(`Booked! ${res.nights} night(s), total $${Number(res.total_price).toFixed(2)}`);
    loadRooms();
    loadMyReservations();
  } catch (err) {
    alert(err.message);
  }
}

async function loadMyReservations() {
  const reservations = await api("/reservations");
  const tbody = document.querySelector("#resTable tbody");
  tbody.innerHTML = "";
  reservations.forEach((v) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${v.room_number}</td><td>${v.room_type}</td>
      <td>${v.check_in}</td><td>${v.check_out}</td>
      <td>$${Number(v.total_price).toFixed(2)}</td><td>${v.status}</td>
      <td>${v.status === "booked"
        ? `<button class="btn small danger" onclick="cancelReservation(${v.id})">Cancel</button>` : ""}</td>`;
    tbody.appendChild(tr);
  });
}

async function cancelReservation(resId) {
  if (!confirm("Cancel this reservation?")) return;
  try {
    await api(`/reservations/${resId}`, { method: "DELETE" });
    loadRooms();
    loadMyReservations();
  } catch (err) {
    alert(err.message);
  }
}
