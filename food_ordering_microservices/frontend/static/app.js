let currentUser = JSON.parse(localStorage.getItem("foodUser") || "null");
let selectedRestaurant = null;

function showMessage(text, isError=false) {
  const el = document.getElementById("message");
  el.textContent = text;
  el.style.color = isError ? "#b42318" : "#167344";
}
function showSection(id) {
  document.querySelectorAll("main section").forEach(s => s.classList.add("hidden"));
  document.getElementById(id).classList.remove("hidden");
  if (id === "restaurants") loadRestaurants();
  if (id === "cart") loadCart();
  if (id === "orders") loadOrders();
}
function updateUserLabel() {
  document.getElementById("user-label").textContent = currentUser ? `Signed in: ${currentUser.name}` : "Not logged in";
}
async function api(url, method="GET", body=null) {
  const options = {method, headers:{"Content-Type":"application/json"}};
  if (body !== null) options.body = JSON.stringify(body);
  const response = await fetch(url, options);
  const result = await response.json();
  if (!response.ok || !result.success) throw new Error(result.message || "Request failed");
  return result.data;
}
async function registerUser(event) {
  event.preventDefault();
  try {
    const user = await api("/api/users/register","POST",{
      name:document.getElementById("reg-name").value,
      email:document.getElementById("reg-email").value,
      phone:document.getElementById("reg-phone").value,
      password:document.getElementById("reg-password").value
    });
    showMessage("Account created. You can now log in.");
    event.target.reset();
  } catch(e) { showMessage(e.message,true); }
}
async function loginUser(event) {
  event.preventDefault();
  try {
    currentUser = await api("/api/users/login","POST",{
      email:document.getElementById("login-email").value,
      password:document.getElementById("login-password").value
    });
    localStorage.setItem("foodUser",JSON.stringify(currentUser));
    updateUserLabel(); showMessage("Login successful."); showSection("restaurants");
  } catch(e) { showMessage(e.message,true); }
}
function logout() {
  currentUser=null; localStorage.removeItem("foodUser"); updateUserLabel();
  showMessage("Logged out.");
}
async function loadRestaurants() {
  try {
    const list=await api("/api/restaurants");
    document.getElementById("restaurant-list").innerHTML=list.map(r=>`
      <div class="card"><h3>${escapeHtml(r.name)}</h3>
      <p>${escapeHtml(r.cuisine)} · ${escapeHtml(r.address)}</p>
      <p class="muted">Rating: ${r.rating}</p>
      <button onclick="loadMenu(${r.id})">View Menu</button></div>`).join("");
  } catch(e){showMessage(e.message,true);}
}
async function loadMenu(restaurantId) {
  selectedRestaurant=restaurantId;
  try {
    const menu=await api(`/api/restaurants/${restaurantId}/menu`);
    document.getElementById("menu-list").innerHTML=menu.map(f=>`
      <div class="card"><h3>${escapeHtml(f.name)}</h3><p>${escapeHtml(f.description||"")}</p>
      <p class="price">₹${Number(f.price).toFixed(2)}</p>
      <button ${f.available ? "" : "disabled"} onclick="addToCart(${restaurantId},${f.id})">Add to cart</button></div>`).join("");
    showMessage("Menu loaded.");
  } catch(e){showMessage(e.message,true);}
}
async function addToCart(restaurantId, foodId) {
  if(!currentUser){showMessage("Please login first.",true);return;}
  try {
    await api(`/api/cart/${currentUser.id}/items`,"POST",{restaurant_id:restaurantId,food_id:foodId,quantity:1});
    showMessage("Food added to cart.");
  } catch(e){showMessage(e.message,true);}
}
async function loadCart() {
  if(!currentUser){showMessage("Please login first.",true);return;}
  try {
    const cart=await api(`/api/cart/${currentUser.id}`);
    const el=document.getElementById("cart-list");
    if(!cart.items.length){el.innerHTML="<p>Your cart is empty.</p>";return;}
    el.innerHTML=cart.items.map(i=>`
      <div class="item-row"><b>${escapeHtml(i.food_name)}</b> — ₹${i.price} ×
      <input style="width:70px" type="number" min="1" value="${i.quantity}" id="qty-${i.id}">
      <button onclick="changeQty(${i.id})">Update</button>
      <button class="secondary" onclick="removeCartItem(${i.id})">Remove</button>
      <span> = ₹${(i.price*i.quantity).toFixed(2)}</span></div>`).join("")+
      `<h3>Total: ₹${cart.total.toFixed(2)}</h3><button class="secondary" onclick="clearCart()">Clear Cart</button>`;
  } catch(e){showMessage(e.message,true);}
}
async function changeQty(itemId) {
  try {await api(`/api/cart/${currentUser.id}/items/${itemId}`,"PUT",{quantity:Number(document.getElementById(`qty-${itemId}`).value)});loadCart();}
  catch(e){showMessage(e.message,true);}
}
async function removeCartItem(itemId) {
  try {await api(`/api/cart/${currentUser.id}/items/${itemId}`,"DELETE");loadCart();showMessage("Item removed.");}
  catch(e){showMessage(e.message,true);}
}
async function clearCart() {
  try {await api(`/api/cart/${currentUser.id}`,"DELETE");loadCart();showMessage("Cart cleared.");}
  catch(e){showMessage(e.message,true);}
}
async function placeOrder() {
  if(!currentUser){showMessage("Please login first.",true);return;}
  try {
    const order=await api("/api/orders","POST",{user_id:currentUser.id});
    showMessage(`Order ${order.order_code} placed. Order ID: ${order.id}`);
    const payment=await api("/api/payments","POST",{order_id:order.id,user_id:currentUser.id,method:"Demo UPI"});
    showMessage(`Order placed and demo payment ${payment.status}. Transaction: ${payment.transaction_id}`);
    showSection("orders");
  } catch(e){showMessage(e.message,true);}
}
async function loadOrders() {
  if(!currentUser){showMessage("Please login first.",true);return;}
  try {
    const orders=await api(`/api/orders/user/${currentUser.id}`);
    document.getElementById("order-list").innerHTML=orders.length ? orders.map(o=>`
      <div class="card"><h3>${escapeHtml(o.order_code)}</h3>
      <p>Order ID: ${o.id} · ${o.created_at}</p><p>Total: ₹${o.total.toFixed(2)}</p>
      <p>Status: ${escapeHtml(o.status)}</p>
      <button onclick="showTracking(${o.id})">Track order</button></div>`).join("") : "<p>No orders yet.</p>";
  } catch(e){showMessage(e.message,true);}
}
async function showTracking(id) {
  document.getElementById("track-id").value=id;
  showSection("tracking"); await trackOrder();
}
async function trackOrder() {
  const id=Number(document.getElementById("track-id").value);
  if(!id){showMessage("Enter a valid order ID.",true);return;}
  try {
    const t=await api(`/api/tracking/order/${id}`);
    document.getElementById("tracking-result").innerHTML=`
      <div class="card"><h3>Order #${t.order_id}</h3>
      <p>Delivery person: ${escapeHtml(t.delivery_person)}</p>
      <p>Phone: ${escapeHtml(t.phone||"Not provided")}</p>
      <p>Delivery status: <b>${escapeHtml(t.status)}</b></p>
      <p class="muted">Last updated: ${t.updated_at}</p></div>`;
  } catch(e){document.getElementById("tracking-result").textContent=e.message;}
}
function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
updateUserLabel();
