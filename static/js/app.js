let events = [];

function dateText(value) {
  return new Date(`${value}T00:00:00`).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function escapeHTML(value) {
  const element = document.createElement("div");
  element.textContent = value ?? "";
  return element.innerHTML;
}

function categoryStyle(category) {
  const map = {
    Music: { icon: "bi-music-note-beamed", bg: "bg-cat-music" },
    Workshop: { icon: "bi-easel2-fill", bg: "bg-cat-workshop" },
    Sports: { icon: "bi-trophy-fill", bg: "bg-cat-sports" },
    Art: { icon: "bi-palette-fill", bg: "bg-cat-art" },
    Technology: { icon: "bi-cpu-fill", bg: "bg-cat-technology" },
    Other: { icon: "bi-stars", bg: "bg-cat-other" },
  };
  return map[category] || map.Other;
}

function availabilityBadge(event) {
  if (!event.is_upcoming) {
    return `<span class="event-seat-float bg-secondary text-white">Completed</span>`;
  }
  if (event.available_seats <= 0) {
    return `<span class="event-seat-float bg-danger text-white">Sold Out</span>`;
  }
  if (event.available_seats <= 15) {
    return `<span class="event-seat-float bg-warning text-dark">${event.available_seats} seats left</span>`;
  }
  return `<span class="event-seat-float bg-success text-white">${event.available_seats} seats open</span>`;
}

function formatPrice(price) {
  return price === 0 ? "Free" : `₹${Number(price).toLocaleString("en-IN")}`;
}

function card(e) {
  const style = categoryStyle(e.category);
  const detailsUrl = `/events/${Number(e.id)}`;
  const description = escapeHTML(e.description || "").slice(0, 90);

  return `
    <div class="col-md-6 col-lg-4">
      <article class="event-card">
        <div class="event-visual ${style.bg}">
          <span class="event-badge-float">${escapeHTML(e.category)}</span>
          ${availabilityBadge(e)}
          <i class="bi ${style.icon}"></i>
        </div>

        <div class="p-4 d-flex flex-column flex-grow-1">
          <h3 class="h5 fw-bold mb-2">${escapeHTML(e.title)}</h3>
          <p class="text-secondary small mb-3 flex-grow-1">
            ${description}${e.description && e.description.length > 90 ? "..." : ""}
          </p>

          <div class="event-meta mb-1 d-flex align-items-center gap-2">
            <i class="bi bi-calendar3 text-primary"></i>
            <span>${dateText(e.date)}</span>
          </div>
          <div class="event-meta mb-3 d-flex align-items-center gap-2">
            <i class="bi bi-geo-alt-fill text-primary"></i>
            <span>${escapeHTML(e.venue)}</span>
          </div>

          <div class="d-flex justify-content-between align-items-center pt-3 border-top">
            <div>
              <span class="small text-secondary d-block">Ticket</span>
              <strong class="fs-5 text-dark">${formatPrice(e.price)}</strong>
            </div>
            <a class="btn btn-sm btn-outline-primary px-3" href="${detailsUrl}">
              View Details <i class="bi bi-arrow-right ms-1"></i>
            </a>
          </div>
        </div>
      </article>
    </div>
  `;
}

function render(id, list) {
  const element = document.getElementById(id);
  if (element) {
    element.innerHTML = list.map(card).join("");
  }
}

function setupEventFilters() {
  const search = document.getElementById("eventSearch");
  const category = document.getElementById("categoryFilter");
  const sortSelect = document.getElementById("sortEvents");
  const upcomingToggle = document.getElementById("upcomingOnlyToggle");
  const noEvents = document.getElementById("noEvents");
  const countBadge = document.getElementById("eventCountBadge");
  const chipButtons = document.querySelectorAll("[data-category-chip]");

  if (!search || !category) return;

  function applyFilters() {
    const query = search.value.toLowerCase().trim();
    const selectedCategory = category.value;
    const sortBy = sortSelect ? sortSelect.value : "date";
    const upcomingOnly = upcomingToggle ? upcomingToggle.checked : false;

    let filtered = events.filter((event) => {
      const matchesText =
        event.title.toLowerCase().includes(query) ||
        event.venue.toLowerCase().includes(query) ||
        (event.description || "").toLowerCase().includes(query);
      const matchesCategory = !selectedCategory || event.category === selectedCategory;
      const matchesUpcoming = !upcomingOnly || event.is_upcoming;
      return matchesText && matchesCategory && matchesUpcoming;
    });

    filtered = [...filtered].sort((a, b) => {
      if (sortBy === "price-asc") return a.price - b.price;
      if (sortBy === "price-desc") return b.price - a.price;
      if (sortBy === "seats") return b.available_seats - a.available_seats;
      return a.date.localeCompare(b.date);
    });

    render("allEvents", filtered);

    if (countBadge) {
      countBadge.textContent = `${filtered.length} event${filtered.length === 1 ? "" : "s"}`;
    }
    if (noEvents) {
      noEvents.classList.toggle("d-none", filtered.length > 0);
    }
  }

  chipButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      chipButtons.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      category.value = btn.dataset.categoryChip;
      applyFilters();
    });
  });

  category.addEventListener("change", () => {
    chipButtons.forEach((b) => {
      b.classList.toggle("active", b.dataset.categoryChip === category.value);
    });
    applyFilters();
  });

  search.addEventListener("input", applyFilters);
  if (sortSelect) sortSelect.addEventListener("change", applyFilters);
  if (upcomingToggle) upcomingToggle.addEventListener("change", applyFilters);

  applyFilters();
}

async function showEventDetails() {
  const detail = document.getElementById("eventDetails");
  if (!detail) return;

  const presetId = detail.dataset.eventId;
  const queryId = new URLSearchParams(location.search).get("id");
  const id = presetId || queryId;

  if (!id || !/^\d+$/.test(id)) {
    detail.innerHTML = `
      <div class="col-12">
        <div class="surface-card p-5 text-center">
          <i class="bi bi-exclamation-circle text-warning fs-1"></i>
          <h2 class="h4 fw-bold mt-3">Invalid Event ID</h2>
          <p class="text-secondary">Please choose a valid event from our catalog.</p>
          <a href="/events" class="btn btn-primary">Back to Events</a>
        </div>
      </div>
    `;
    return;
  }

  try {
    const response = await fetch(`/api/events/${id}`);
    if (response.status === 404) {
      detail.innerHTML = `
        <div class="col-12">
          <div class="surface-card p-5 text-center">
            <i class="bi bi-calendar-x text-danger fs-1"></i>
            <h2 class="h4 fw-bold mt-3">Event Not Found</h2>
            <p class="text-secondary">This event may have been removed or the link is outdated.</p>
            <a href="/events" class="btn btn-primary">Explore Events</a>
          </div>
        </div>
      `;
      return;
    }

    if (!response.ok) throw new Error("Unable to load event details");

    const event = await response.json();
    const style = categoryStyle(event.category);
    const csrfToken = detail.dataset.csrfToken || "";
    const isLoggedIn = detail.dataset.loggedIn === "true";
    const maxSeats = Math.min(10, Math.max(1, event.available_seats));
    const occupancy = event.capacity > 0
      ? Math.min(100, Math.round((event.booked_seats / event.capacity) * 100))
      : 0;
    const canBook = event.is_upcoming && event.available_seats > 0;

    let bookingArea = "";
    if (!event.is_upcoming) {
      bookingArea = `
        <div class="alert alert-secondary border-0 mb-0">
          <i class="bi bi-clock-history me-2"></i>This event has already taken place and bookings are closed.
        </div>
      `;
    } else if (event.available_seats <= 0) {
      bookingArea = `
        <div class="alert alert-danger border-0 mb-0">
          <i class="bi bi-x-octagon me-2"></i>All seats for this event are currently sold out.
        </div>
      `;
    } else if (!isLoggedIn) {
      bookingArea = `
        <div class="p-3 rounded-3 bg-light border d-flex flex-column flex-sm-row justify-content-between align-items-sm-center gap-3">
          <div>
            <div class="fw-semibold">Ready to reserve your spot?</div>
            <div class="small text-secondary">Sign in to complete your booking instantly.</div>
          </div>
          <a href="/login?next=/events/${Number(event.id)}" class="btn btn-primary px-4">
            <i class="bi bi-box-arrow-in-right me-1"></i>Login to Book
          </a>
        </div>
      `;
    } else {
      const isPaid = event.price > 0;
      bookingArea = `
        <form id="bookingForm" method="POST" action="/book-event/${Number(event.id)}" class="surface-card p-4 bg-light border">
          <input type="hidden" name="csrf_token" value="${escapeHTML(csrfToken)}" />
          <input type="hidden" id="paymentMethodInput" name="payment_method" value="${isPaid ? "" : "Free"}" />
          <input type="hidden" id="paymentReferenceInput" name="payment_reference" value="${isPaid ? "" : "FREE-PASS"}" />
          <div class="row g-3 align-items-end">
            <div class="col-sm-5">
              <label for="quantity" class="form-label fw-semibold">Number of Seats</label>
              <input
                type="number"
                id="quantity"
                name="quantity"
                class="form-control"
                value="1"
                min="1"
                max="${maxSeats}"
                required
              />
            </div>
            <div class="col-sm-7">
              <div class="d-flex justify-content-between align-items-center mb-2">
                <span class="small text-secondary">Total Payable</span>
                <strong id="totalPayable" class="fs-5 text-primary">${formatPrice(event.price)}</strong>
              </div>
              ${
                isPaid
                  ? `<button type="button" id="openPaymentGatewayBtn" class="btn btn-primary w-100 py-2">
                      <i class="bi bi-credit-card me-2"></i>Proceed to Payment
                    </button>`
                  : `<button type="submit" class="btn btn-primary w-100 py-2">
                      <i class="bi bi-ticket-perforated me-2"></i>Confirm Free Booking
                    </button>`
              }
            </div>
          </div>
          <p class="small text-secondary mt-2 mb-0">
            Maximum ${maxSeats} seat(s) per transaction. ${isPaid ? "Simulated checkout with instant confirmation." : "Instant confirmation."}
          </p>
        </form>
      `;
    }

    const encodedVenue = encodeURIComponent(event.venue || "");
    const embedMapUrl = `https://maps.google.com/maps?q=${encodedVenue}&t=&z=15&ie=UTF8&iwloc=&output=embed`;
    const externalMapUrl = `https://www.google.com/maps/search/?api=1&query=${encodedVenue}`;

    detail.innerHTML = `
      <div class="col-lg-5">
        <div class="event-visual event-visual-lg ${style.bg}">
          <span class="event-badge-float">${escapeHTML(event.category)}</span>
          ${availabilityBadge(event)}
          <i class="bi ${style.icon}"></i>
        </div>
      </div>

      <div class="col-lg-7">
        <div class="surface-card p-4 p-lg-5 h-100 d-flex flex-column justify-content-between">
          <div>
            <div class="d-flex flex-wrap align-items-center gap-2 mb-3">
              <span class="eyebrow">${escapeHTML(event.category)}</span>
              ${canBook ? '<span class="badge text-bg-success-subtle text-success border border-success-subtle">Bookings Open</span>' : ""}
            </div>

            <h1 class="fw-bold mb-3">${escapeHTML(event.title)}</h1>
            <p class="text-secondary fs-6 mb-4">${escapeHTML(event.description)}</p>

            <div class="row g-3 mb-4">
              <div class="col-sm-6">
                <div class="p-3 rounded-3 bg-light border h-100">
                  <div class="small text-secondary mb-1"><i class="bi bi-calendar3 text-primary me-1"></i> Event Date</div>
                  <div class="fw-semibold">${dateText(event.date)}</div>
                </div>
              </div>
              <div class="col-sm-6">
                <div class="p-3 rounded-3 bg-light border h-100">
                  <div class="small text-secondary mb-1"><i class="bi bi-geo-alt-fill text-primary me-1"></i> Venue</div>
                  <div class="fw-semibold">${escapeHTML(event.venue)}</div>
                </div>
              </div>
            </div>

            <div class="mb-4">
              <div class="d-flex justify-content-between small fw-semibold mb-1">
                <span>Seat Availability</span>
                <span>${event.available_seats} of ${event.capacity} left</span>
              </div>
              <div class="progress" style="height: 8px;">
                <div class="progress-bar bg-primary" style="width: ${occupancy}%"></div>
              </div>
            </div>

            <div class="d-flex align-items-baseline gap-2 mb-4">
              <span class="text-secondary small">Ticket Price:</span>
              <span class="h2 fw-bold text-primary mb-0">${formatPrice(event.price)}</span>
              ${event.price > 0 ? '<span class="small text-secondary">/ seat</span>' : ""}
            </div>
          </div>

          ${bookingArea}
        </div>
      </div>

      <div class="col-12">
        <div class="surface-card p-4">
          <div class="d-flex flex-column flex-sm-row justify-content-between align-items-sm-center gap-2 mb-3">
            <div>
              <span class="eyebrow mb-2"><i class="bi bi-map me-1"></i>Venue Map</span>
              <h2 class="h5 fw-bold mb-0">${escapeHTML(event.venue)}</h2>
            </div>
            <a
              href="${externalMapUrl}"
              target="_blank"
              rel="noopener noreferrer"
              class="btn btn-sm btn-outline-primary"
            >
              <i class="bi bi-box-arrow-up-right me-1"></i>Open in Google Maps
            </a>
          </div>
          <iframe
            class="venue-map-frame"
            title="Map of ${escapeHTML(event.venue)}"
            src="${embedMapUrl}"
            loading="lazy"
            referrerpolicy="no-referrer-when-downgrade"
          ></iframe>
        </div>
      </div>
    `;

    const qtyInput = document.getElementById("quantity");
    const totalEl = document.getElementById("totalPayable");
    if (qtyInput && totalEl) {
      qtyInput.addEventListener("input", () => {
        const qty = Math.min(maxSeats, Math.max(1, Number(qtyInput.value) || 1));
        totalEl.textContent = formatPrice(event.price * qty);
      });
    }

    setupStaticPaymentGateway(event, maxSeats);
  } catch (error) {
    console.error("Event details error:", error);
    detail.innerHTML = `
      <div class="col-12">
        <div class="alert alert-danger">Unable to load event details. Please refresh and try again.</div>
      </div>
    `;
  }
}

async function loadEvents() {
  const needsEvents =
    document.getElementById("featuredEvents") ||
    document.getElementById("allEvents");

  if (!needsEvents) return;

  try {
    const response = await fetch("/api/events");
    if (!response.ok) throw new Error("Unable to fetch events");

    events = await response.json();
    if (!Array.isArray(events)) throw new Error("Invalid event data received");

    const upcoming = events.filter((e) => e.is_upcoming);
    const featured = (upcoming.length ? upcoming : events).slice(0, 3);
    render("featuredEvents", featured);
    render("allEvents", events);
    setupEventFilters();
  } catch (error) {
    console.error("Event loading error:", error);
    const container = document.getElementById("allEvents") || document.getElementById("featuredEvents");
    if (container) {
      container.innerHTML = `
        <div class="col-12">
          <div class="alert alert-warning mb-0">Unable to load events right now. Please try again later.</div>
        </div>
      `;
    }
  }
}

function setupPasswordToggles() {
  document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = document.getElementById(btn.dataset.togglePassword);
      if (!target) return;
      const isHidden = target.type === "password";
      target.type = isHidden ? "text" : "password";
      btn.innerHTML = isHidden ? '<i class="bi bi-eye-slash"></i>' : '<i class="bi bi-eye"></i>';
    });
  });
}

function setupForms() {
  const reg = document.getElementById("registerForm");
  if (reg) {
    const pw = document.getElementById("regPassword");
    const confirmPw = document.getElementById("confirmPassword");
    const msg = document.getElementById("formMessage");

    reg.addEventListener("submit", (event) => {
      if (pw && confirmPw && pw.value !== confirmPw.value) {
        event.preventDefault();
        if (msg) {
          msg.textContent = "Passwords do not match.";
          msg.className = "small text-danger mb-3";
        }
        confirmPw.focus();
      }
    });
  }
}

function ensurePaymentGatewayModal() {
  let modalEl = document.getElementById("paymentGatewayModal");
  if (modalEl) return modalEl;

  const wrapper = document.createElement("div");
  wrapper.innerHTML = `
    <div class="modal fade" id="paymentGatewayModal" tabindex="-1" aria-hidden="true">
      <div class="modal-dialog modal-dialog-centered modal-lg">
        <div class="modal-content border-0 shadow-lg rounded-4 overflow-hidden">
          <div class="payment-modal-header p-4 text-white d-flex justify-content-between align-items-center">
            <div>
              <div class="d-flex align-items-center gap-2 mb-1">
                <span class="badge bg-white text-primary fw-bold">EventEase Pay</span>
                <span class="badge bg-success-subtle text-success border border-success-subtle">
                  <i class="bi bi-shield-lock-fill me-1"></i>Demo Payment Gateway
                </span>
              </div>
              <h5 class="modal-title fw-bold mb-0">Complete Your Ticket Payment</h5>
            </div>
            <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal" aria-label="Close"></button>
          </div>
          <div class="modal-body p-4">
            <div class="payment-summary-box p-3 rounded-3 mb-4 d-flex flex-column flex-sm-row justify-content-between align-items-sm-center gap-2">
              <div>
                <div class="small text-secondary">Order Summary</div>
                <div class="fw-bold" id="payEventTitle">Event</div>
                <div class="small text-secondary" id="paySeatSummary">1 seat(s)</div>
              </div>
              <div class="text-sm-end">
                <div class="small text-secondary">Amount Payable</div>
                <div class="h4 fw-bold text-primary mb-0" id="payTotalAmount">₹0</div>
              </div>
            </div>
            <ul class="nav nav-pills nav-fill gap-2 mb-4" id="paymentMethodTabs" role="tablist">
              <li class="nav-item" role="presentation">
                <button class="nav-link active" id="tab-card" data-bs-toggle="pill" data-bs-target="#paneCard" data-payment-method="Card" type="button" role="tab">
                  <i class="bi bi-credit-card me-1"></i>Debit / Credit Card
                </button>
              </li>
              <li class="nav-item" role="presentation">
                <button class="nav-link" id="tab-upi" data-bs-toggle="pill" data-bs-target="#paneUpi" data-payment-method="UPI" type="button" role="tab">
                  <i class="bi bi-upc-scan me-1"></i>UPI
                </button>
              </li>
              <li class="nav-item" role="presentation">
                <button class="nav-link" id="tab-netbanking" data-bs-toggle="pill" data-bs-target="#paneNetBanking" data-payment-method="Net Banking" type="button" role="tab">
                  <i class="bi bi-bank me-1"></i>Net Banking
                </button>
              </li>
            </ul>
            <div class="tab-content mb-3">
              <div class="tab-pane fade show active" id="paneCard" role="tabpanel">
                <div class="d-flex justify-content-between align-items-center mb-2">
                  <span class="small text-secondary">Visa, Mastercard &amp; RuPay supported (Test Mode)</span>
                  <button type="button" id="fillDemoCardBtn" class="btn btn-sm btn-soft-primary">
                    <i class="bi bi-magic me-1"></i>Fill Demo Card
                  </button>
                </div>
                <div class="row g-3">
                  <div class="col-12">
                    <label class="form-label small fw-semibold" for="cardHolder">Cardholder Name</label>
                    <input type="text" id="cardHolder" class="form-control" placeholder="e.g. Aarav Sharma" maxlength="80" />
                  </div>
                  <div class="col-12">
                    <label class="form-label small fw-semibold" for="cardNumber">Card Number</label>
                    <input type="text" id="cardNumber" class="form-control" placeholder="4532 8910 2345 6789" maxlength="19" inputmode="numeric" />
                  </div>
                  <div class="col-6">
                    <label class="form-label small fw-semibold" for="cardExpiry">Expiry (MM/YY)</label>
                    <input type="text" id="cardExpiry" class="form-control" placeholder="08/29" maxlength="5" />
                  </div>
                  <div class="col-6">
                    <label class="form-label small fw-semibold" for="cardCvv">CVV</label>
                    <input type="password" id="cardCvv" class="form-control" placeholder="123" maxlength="3" inputmode="numeric" />
                  </div>
                </div>
              </div>
              <div class="tab-pane fade" id="paneUpi" role="tabpanel">
                <div class="mb-3">
                  <div class="small text-secondary mb-2">Quick Select UPI App</div>
                  <div class="d-flex flex-wrap gap-2">
                    <button type="button" class="chip-btn" data-upi-sample="student@okicici">GPay</button>
                    <button type="button" class="chip-btn" data-upi-sample="student@ybl">PhonePe</button>
                    <button type="button" class="chip-btn" data-upi-sample="student@paytm">Paytm</button>
                    <button type="button" class="chip-btn" data-upi-sample="student@upi">BHIM</button>
                  </div>
                </div>
                <label class="form-label small fw-semibold" for="upiId">Enter UPI ID</label>
                <input type="text" id="upiId" class="form-control" placeholder="yourname@okaxis" />
              </div>
              <div class="tab-pane fade" id="paneNetBanking" role="tabpanel">
                <label class="form-label small fw-semibold" for="bankSelect">Select Your Bank</label>
                <select id="bankSelect" class="form-select">
                  <option value="">Choose a bank</option>
                  <option value="State Bank of India">State Bank of India (SBI)</option>
                  <option value="HDFC Bank">HDFC Bank</option>
                  <option value="ICICI Bank">ICICI Bank</option>
                  <option value="Axis Bank">Axis Bank</option>
                  <option value="Canara Bank">Canara Bank</option>
                </select>
              </div>
            </div>
            <div id="paymentGatewayError" class="alert alert-danger py-2 small d-none mb-3" role="alert"></div>
            <div class="d-flex flex-column flex-sm-row justify-content-between align-items-sm-center gap-2 pt-3 border-top">
              <span class="small text-secondary"><i class="bi bi-info-circle me-1"></i>Static checkout simulation — no real money is deducted.</span>
              <button type="button" id="confirmPaymentBtn" class="btn btn-primary px-4 py-2">
                <i class="bi bi-lock-fill me-2"></i>Pay &amp; Confirm Booking
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  `;
  modalEl = wrapper.firstElementChild;
  document.body.appendChild(modalEl);
  return modalEl;
}

function setupStaticPaymentGateway(event, maxSeats) {
  const openBtn = document.getElementById("openPaymentGatewayBtn");
  const bookingForm = document.getElementById("bookingForm");
  if (!openBtn || !bookingForm) return;

  const modalEl = ensurePaymentGatewayModal();

  const modal = typeof bootstrap !== "undefined" ? bootstrap.Modal.getOrCreateInstance(modalEl) : null;
  const errorBox = document.getElementById("paymentGatewayError");
  const confirmBtn = document.getElementById("confirmPaymentBtn");
  const cardNumber = document.getElementById("cardNumber");
  const cardExpiry = document.getElementById("cardExpiry");
  const fillDemoBtn = document.getElementById("fillDemoCardBtn");
  const upiInput = document.getElementById("upiId");
  const paymentMethodInput = document.getElementById("paymentMethodInput");
  const paymentReferenceInput = document.getElementById("paymentReferenceInput");

  function openGatewayModal() {
    const qtyInput = document.getElementById("quantity");
    const qty = Math.min(maxSeats, Math.max(1, Number(qtyInput ? qtyInput.value : 1) || 1));
    if (qtyInput) qtyInput.value = qty;

    document.getElementById("payEventTitle").textContent = event.title;
    document.getElementById("paySeatSummary").textContent = `${qty} seat(s) × ${formatPrice(event.price)}`;
    document.getElementById("payTotalAmount").textContent = formatPrice(event.price * qty);
    clearPayError();
    if (modal) {
      modal.show();
    } else {
      modalEl.classList.add("show");
      modalEl.style.display = "block";
    }
  }

  function showPayError(message) {
    if (!errorBox) return;
    errorBox.textContent = message;
    errorBox.classList.remove("d-none");
  }

  function clearPayError() {
    if (!errorBox) return;
    errorBox.textContent = "";
    errorBox.classList.add("d-none");
  }

  if (cardNumber) {
    cardNumber.addEventListener("input", () => {
      const digits = cardNumber.value.replace(/\D/g, "").slice(0, 16);
      cardNumber.value = digits.replace(/(.{4})/g, "$1 ").trim();
    });
  }

  if (cardExpiry) {
    cardExpiry.addEventListener("input", () => {
      const digits = cardExpiry.value.replace(/\D/g, "").slice(0, 4);
      cardExpiry.value = digits.length > 2 ? `${digits.slice(0, 2)}/${digits.slice(2)}` : digits;
    });
  }

  if (fillDemoBtn) {
    fillDemoBtn.addEventListener("click", () => {
      document.getElementById("cardHolder").value = "Aarav Sharma";
      cardNumber.value = "4532 8910 2345 6789";
      cardExpiry.value = "08/29";
      document.getElementById("cardCvv").value = "123";
      clearPayError();
    });
  }

  modalEl.querySelectorAll("[data-upi-sample]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (upiInput) upiInput.value = btn.dataset.upiSample;
      clearPayError();
    });
  });

  openBtn.addEventListener("click", openGatewayModal);

  bookingForm.addEventListener("submit", (e) => {
    if (event.price > 0 && (!paymentMethodInput.value || !paymentReferenceInput.value)) {
      e.preventDefault();
      openGatewayModal();
    }
  });

  if (confirmBtn) {
    confirmBtn.addEventListener("click", () => {
      clearPayError();
      const activeTab = modalEl.querySelector("#paymentMethodTabs .nav-link.active");
      const method = activeTab ? activeTab.dataset.paymentMethod : "Card";

      if (method === "Card") {
        const holder = document.getElementById("cardHolder").value.trim();
        const digits = cardNumber.value.replace(/\D/g, "");
        const expiry = cardExpiry.value.trim();
        const cvv = document.getElementById("cardCvv").value.trim();
        if (holder.length < 2) return showPayError("Enter the cardholder name.");
        if (digits.length !== 16) return showPayError("Enter a valid 16-digit card number (or click Fill Demo Card).");
        if (!/^(0[1-9]|1[0-2])\/\d{2}$/.test(expiry)) return showPayError("Enter a valid expiry date in MM/YY format.");
        if (!/^\d{3}$/.test(cvv)) return showPayError("Enter a valid 3-digit CVV.");
      } else if (method === "UPI") {
        const upi = upiInput ? upiInput.value.trim() : "";
        if (!/^[\w.\-]{2,}@[a-zA-Z]{2,}$/.test(upi)) {
          return showPayError("Enter a valid UPI ID (e.g. student@okicici).");
        }
      } else if (method === "Net Banking") {
        const bank = document.getElementById("bankSelect").value;
        if (!bank) return showPayError("Please choose your bank to continue.");
      }

      confirmBtn.disabled = true;
      confirmBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Processing Payment...';

      const txnRef = `TXN-EE-${Math.floor(100000 + Math.random() * 900000)}`;
      document.getElementById("paymentMethodInput").value = method;
      document.getElementById("paymentReferenceInput").value = txnRef;

      setTimeout(() => {
        bookingForm.submit();
      }, 900);
    });
  }
}

function setupTicketModal() {
  const modal = document.getElementById("ticketModal");
  if (!modal) return;

  modal.addEventListener("show.bs.modal", (event) => {
    const btn = event.relatedTarget;
    if (!btn) return;
    document.getElementById("ticketCode").textContent = `EE-${String(btn.dataset.bookingId).padStart(5, "0")}`;
    document.getElementById("ticketEvent").textContent = btn.dataset.title;
    document.getElementById("ticketDate").textContent = btn.dataset.date;
    document.getElementById("ticketVenue").textContent = btn.dataset.venue;
    document.getElementById("ticketHolder").textContent = btn.dataset.holder;
    document.getElementById("ticketQty").textContent = `${btn.dataset.qty} seat(s)`;
    document.getElementById("ticketAmount").textContent =
      Number(btn.dataset.amount) === 0 ? "Free" : `₹${Number(btn.dataset.amount).toLocaleString("en-IN")}`;
    document.getElementById("ticketStatus").textContent = btn.dataset.status;
    const methodEl = document.getElementById("ticketPayMethod");
    const refEl = document.getElementById("ticketPayRef");
    if (methodEl) methodEl.textContent = btn.dataset.paymentMethod || "Confirmed";
    if (refEl) refEl.textContent = btn.dataset.paymentRef || `EE-${String(btn.dataset.bookingId).padStart(5, "0")}`;
  });
}

function setupAdminSearch() {
  const eventSearch = document.getElementById("adminEventSearch");
  if (eventSearch) {
    eventSearch.addEventListener("input", () => {
      const q = eventSearch.value.toLowerCase().trim();
      document.querySelectorAll("#adminEventsTable tbody tr[data-search]").forEach((row) => {
        row.classList.toggle("d-none", !row.dataset.search.includes(q));
      });
    });
  }

  const bookingSearch = document.getElementById("adminBookingSearch");
  if (bookingSearch) {
    bookingSearch.addEventListener("input", () => {
      const q = bookingSearch.value.toLowerCase().trim();
      document.querySelectorAll("#adminBookingsTable tbody tr[data-search]").forEach((row) => {
        row.classList.toggle("d-none", !row.dataset.search.includes(q));
      });
    });
  }
}

document.addEventListener("DOMContentLoaded", () => {
  loadEvents();
  showEventDetails();
  setupPasswordToggles();
  setupForms();
  setupTicketModal();
  setupAdminSearch();
});
