(() => {
  const byId = id => document.getElementById(id);
  let activeCityId = null;
  const api = async (url, options = {}) => {
    const response = await fetch(url, { credentials: 'same-origin', ...options,
      headers: { ...(options.headers || {}), ...(options.body ? {'Content-Type':'application/json'} : {}) } });
    if (response.status === 401) { location.href = '/'; throw new Error('نشست شما منقضی شده است.'); }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || 'ارتباط با سرور ناموفق بود.');
    return data;
  };
  const escapeHtml = value => String(value ?? '').replace(/[&<>\"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',"'":'&#39;'}[ch]));
  const empty = text => `<p class="city-menu-empty">${text}</p>`;
  const renderList = (items, render) => items.length ? items.map(render).join('') : empty('موردی ثبت نشده است.');

  async function openCityMenu(cityId) {
    if (!cityId) return;
    activeCityId = cityId;
    byId('city-menu-backdrop').hidden = false;
    byId('city-menu-content').hidden = true;
    byId('city-menu-status').hidden = false;
    byId('city-menu-status').textContent = 'در حال دریافت اطلاعات شهر…';
    try {
      const city = await api(`/api/cities/${encodeURIComponent(cityId)}`);
      if (activeCityId !== cityId) return;
      byId('city-menu-title').textContent = city.name || `شهر ${city.id}`;
      byId('city-menu-subtitle').textContent = `شناسه: ${city.id} · مختصات: ${city.coordinates ? city.coordinates.join('، ') : 'نامشخص'} · کشور: ${city.country.name}`;
      byId('city-menu-buildings').innerHTML = renderList(city.buildings, x => `<div class="city-menu-row"><span>${escapeHtml(x.name)}</span><b>× ${x.amount}</b></div>`);
      byId('city-menu-inventory').innerHTML = renderList(city.inventory, x => `<div class="city-menu-row"><span>${escapeHtml(x.name)}</span><b>${x.quantity}</b></div>`);
      byId('city-menu-cards').innerHTML = renderList(city.cards, x => `<div class="city-menu-row"><span>${escapeHtml(x.name)}</span><b>× ${x.amount}</b></div>`);
      const select = byId('city-menu-building-select');
      select.innerHTML = city.available_buildings.map(x => `<option value="${x.id}">${escapeHtml(x.name)}</option>`).join('');
      byId('city-menu-build-form').hidden = !city.is_owner;
      byId('city-menu-content').hidden = false;
      byId('city-menu-status').hidden = true;
    } catch (error) {
      byId('city-menu-status').textContent = error.message;
    }
  }

  async function buildInCity() {
    if (!activeCityId) return;
    const buildingId = Number(byId('city-menu-building-select').value);
    const amount = Number(byId('city-menu-building-amount').value);
    if (!buildingId || !Number.isInteger(amount) || amount < 1) {
      byId('city-menu-status').hidden = false;
      byId('city-menu-status').textContent = 'ساختمان و تعداد معتبر انتخاب کنید.';
      return;
    }
    byId('city-menu-build-submit').disabled = true;
    try {
      await api(`/api/cities/${activeCityId}/buildings`, {method:'POST', body:JSON.stringify({building_id:buildingId, amount})});
      await openCityMenu(activeCityId);
    } catch (error) {
      byId('city-menu-status').hidden = false;
      byId('city-menu-status').textContent = error.message;
    } finally {
      byId('city-menu-build-submit').disabled = false;
    }
  }

  function closeCityMenu() { byId('city-menu-backdrop').hidden = true; activeCityId = null; }
  window.openCityMenu = openCityMenu;
  document.addEventListener('click', event => {
    if (event.target.id === 'city-menu-close' || event.target.id === 'city-menu-backdrop') closeCityMenu();
    if (event.target.id === 'city-menu-build-submit') buildInCity();
  });
})();
