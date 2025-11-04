(function(){
  function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
      const cookies = document.cookie.split(';');
      for (let i = 0; i < cookies.length; i++) {
        const cookie = cookies[i].trim();
        if (cookie.substring(0, name.length + 1) === (name + '=')) {
          cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
          break;
        }
      }
    }
    return cookieValue;
  }
  const csrftoken = getCookie('csrftoken');

  let currencySelect = document.getElementById('currency-select');
  let currency = currencySelect ? currencySelect.value : 'INR';
  let rates = {INR: 1.0};

  function fetchRates() {
    return fetch(`/api/currency/rates/?symbols=INR,USD,EUR,GBP`, {credentials: 'same-origin'})
      .then(r => r.json())
      .then(data => { if (data && data.ok) { rates = data.rates || {INR: 1.0}; } })
      .catch(() => {});
  }

  function fmt(val, code) {
    const num = Number(val);
    const fixed = (num || 0).toFixed(2);
    if (code === 'USD') return `$ ${fixed}`;
    if (code === 'EUR') return `€ ${fixed}`;
    if (code === 'GBP') return `£ ${fixed}`;
    return `₹ ${fixed}`;
  }

  function renderPrices() {
    document.querySelectorAll('[data-price-in-inr]').forEach(el => {
      const inr = parseFloat(el.getAttribute('data-price-in-inr') || '0');
      const rate = (rates && rates[currency]) ? rates[currency] : 1.0;
      const converted = inr * rate;
      if (el.classList.contains('converted-price')) {
        el.textContent = `(${fmt(converted, currency)})`;
        return;
      }
      let target = el.querySelector('.converted-price');
      if (!target && el.nextElementSibling && el.nextElementSibling.classList.contains('converted-price')) {
        target = el.nextElementSibling;
      }
      if (target) {
        target.textContent = `(${fmt(converted, currency)})`;
      }
    });
  }

  function post(url, data) {
    const formData = new URLSearchParams();
    Object.keys(data).forEach(k => formData.append(k, data[k]));
    return fetch(url, {
      method: 'POST',
      headers: { 'X-CSRFToken': csrftoken },
      body: formData,
      credentials: 'same-origin'
    }).then(r => r.json());
  }

  function updateCartCount(n) {
    const el = document.getElementById('cart-count');
    if (el && typeof n === 'number') el.textContent = n;
  }

  function recomputeCartTotals() {
    let totalINR = 0;
    document.querySelectorAll('.item-subtotal[data-price-in-inr]').forEach(td => {
      const v = parseFloat(td.getAttribute('data-price-in-inr') || '0');
      totalINR += (isNaN(v) ? 0 : v);
    });
    const totalEl = document.getElementById('cart-total');
    if (totalEl) {
      totalEl.setAttribute('data-price-in-inr', String(totalINR.toFixed(2)));
      totalEl.textContent = `₹ ${totalINR.toFixed(2)}`;
      renderPrices();
    }
  }

  document.addEventListener('click', function(e){
    const btn = e.target.closest('.add-to-cart');
    if (!btn) return;
    const productId = btn.getAttribute('data-product-id');
    let qty = 1;
    const qtyInput = document.getElementById('qty');
    if (qtyInput) { qty = Math.max(1, parseInt(qtyInput.value || '1')); }
    post('/api/cart/add/', {product_id: productId, quantity: qty})
      .then(data => { if (data && data.ok) { updateCartCount(data.cart_count); } });
  });

  document.addEventListener('change', function(e){
    const input = e.target.closest('.cart-qty');
    if (!input) return;
    const row = input.closest('tr');
    const productId = row.getAttribute('data-product-id');
    const quantity = Math.max(0, parseInt(input.value || '1'));
    post('/api/cart/update/', {product_id: productId, quantity: quantity})
      .then(data => {
        if (data && data.ok) {
          updateCartCount(data.cart_count);
          const priceCell = row.querySelector('[data-price-in-inr]');
          const unitINR = parseFloat(priceCell.getAttribute('data-price-in-inr') || '0');
          const subtotalCell = row.querySelector('.item-subtotal');
          const subtotal = unitINR * Math.max(1, quantity);
          subtotalCell.setAttribute('data-price-in-inr', String(subtotal.toFixed(2)));
          subtotalCell.childNodes[0].nodeValue = `₹ ${subtotal.toFixed(2)} `;
          renderPrices();
          recomputeCartTotals();
        }
      });
  });

  document.addEventListener('click', function(e){
    const btn = e.target.closest('.remove-from-cart');
    if (!btn) return;
    const row = btn.closest('tr');
    const productId = row.getAttribute('data-product-id');
    post('/api/cart/remove/', {product_id: productId})
      .then(data => {
        if (data && data.ok) {
          updateCartCount(data.cart_count);
          row.remove();
          recomputeCartTotals();
        }
      });
  });

  if (currencySelect) {
    currencySelect.addEventListener('change', function(){
      currency = currencySelect.value;
      post('/api/currency/select/', {currency})
        .then(() => fetchRates())
        .then(() => renderPrices());
    });
  }

  document.addEventListener('DOMContentLoaded', function(){
    fetchRates().then(renderPrices);
  });
})();
