(() => {
  const statusElements = document.querySelectorAll('[data-flight-status]');
  const manualStatuses = new Set(['delayed', 'cancelled']);
  const statusClasses = {
    'Scheduled': 'flight-status-label--scheduled',
    'Departed': 'flight-status-label--departed',
    'Delayed': 'flight-status-label--delayed',
    'Cancelled': 'flight-status-label--cancelled',
    'Landed': 'flight-status-label--landed',
  };
  const allStatusClasses = Object.values(statusClasses);

  function updateStatuses() {
    const now = Date.now() / 1000;

    statusElements.forEach((element) => {
      if (manualStatuses.has(element.dataset.manualStatus)) {
        return;
      }

      const departure = Number(element.dataset.departureTime);
      if (!Number.isFinite(departure)) {
        return;
      }

      let status = 'Scheduled';
      if (now >= departure) {
        const arrival = Number(element.dataset.arrivalTime);
        status = Number.isFinite(arrival) && arrival > 0 && now >= arrival
          ? 'Landed'
          : 'Departed';
      }

      const statusLabel = element.querySelector('[data-status-label]');
      statusLabel.textContent = status;
      statusLabel.classList.remove(...allStatusClasses);
      statusLabel.classList.add(statusClasses[status]);
    });
  }

  updateStatuses();
  window.setInterval(updateStatuses, 30000);
})();
