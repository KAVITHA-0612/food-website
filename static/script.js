
let cart = [];

// Add food to cart
function addToCart(foodName, price) {
    const existingItem = cart.find(item => item.name === foodName);

    if (existingItem) {
        existingItem.quantity++;
    } else {
        cart.push({
            name: foodName,
            price: price,
            quantity: 1
        });
    }

    displayCart();
}

// Display cart items
function displayCart() {
    const cartItems = document.getElementById("cart-items");
    const cartTotal = document.getElementById("cart-total");
    const cartCount = document.getElementById("cart-count");

    cartItems.innerHTML = "";

    let total = 0;
    let totalItems = 0;

    if (cart.length === 0) {
        cartItems.innerHTML = '<p class="empty-cart">Your cart is empty!</p>';
    }

    cart.forEach((item, index) => {
        total += item.price * item.quantity;
        totalItems += item.quantity;

        cartItems.innerHTML += `
            <div class="cart-item">
                <div class="cart-item-info">
                    <h3>${item.name}</h3>
                    <p>₹${item.price} x ${item.quantity}</p>
                </div>

                <div class="cart-controls">
                    <button onclick="changeQuantity(${index}, -1)">−</button>
                    <span>${item.quantity}</span>
                    <button onclick="changeQuantity(${index}, 1)">+</button>
                    <button class="remove-btn" onclick="removeItem(${index})">Remove</button>
                </div>
            </div>
        `;
    });

    cartTotal.textContent = total;

    if (cartCount) {
        cartCount.textContent = totalItems;
    }
}

// Change quantity
function changeQuantity(index, change) {
    cart[index].quantity += change;

    if (cart[index].quantity <= 0) {
        cart.splice(index, 1);
    }

    displayCart();
}

// Remove item
function removeItem(index) {
    cart.splice(index, 1);
    displayCart();
}

// Open cart
function openCart() {
    document.getElementById("cart").scrollIntoView({
        behavior: "smooth"
    });
}

async function checkout() {
    if (cart.length === 0) {
        alert("Your cart is empty!");
        return;
    }

    const name = document.getElementById("customer-name").value.trim();
    const phone = document.getElementById("customer-phone").value.trim();
    const address = document.getElementById("customer-address").value.trim();

    if (name.length < 2) {
        alert("Please enter a valid Name (at least 2 characters).");
        return;
    }

    if (!/^[6-9]\d{9}$/.test(phone)) {
        alert("Please enter a valid 10-digit mobile number.");
        return;
    }

    if (address.length < 5) {
        alert("Please enter a complete delivery address.");
        return;
    }

    try {
        const response = await fetch("/checkout", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                cart: cart,
                customer_name: name,
                phone: phone,
                address: address
            })
        });

        const data = await response.json();

        if (response.ok) {
            alert(data.message + "\nOrder ID: #" + data.order_id + "\nTotal: ₹" + data.total);
            cart = [];
            displayCart();
            document.getElementById("customer-name").value = "";
            document.getElementById("customer-phone").value = "";
            document.getElementById("customer-address").value = "";
        } else {
            alert(data.message || "Checkout failed!");
        }
    } catch (error) {
        console.error("Checkout error:", error);
        alert("Unable to connect to the server. Please try again.");
    }
}

    displayCart();