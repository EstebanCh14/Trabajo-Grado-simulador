const API_URL = '/api/transactions';
const CLEAR_URL = '/api/clear-dashboard';

function estadoBadge(estado) {
  return `<span class="badge ${estado}">${estado}</span>`;
}

async function refreshTransactions() {
  try {
    const response = await fetch(API_URL);
    const data = await response.json();

    const txs = (data.transactions || []).slice().reverse();
    const latest = txs.slice(0, 30);

    const body = document.getElementById('transactions-body');
    body.innerHTML = latest
      .map(
        (tx) => `
          <tr>
            <td>${tx.id}</td>
            <td>${tx.Ciudad}</td>
            <td>$${Number(tx.Monto_USD).toFixed(2)}</td>
            <td>${tx.Dispositivo_Transaccion}</td>
            <td>${tx.Hora}:00</td>
            <td>${tx.risk_score}</td>
            <td>${estadoBadge(tx.estado)}</td>
          </tr>
        `,
      )
      .join('');

    const sospechosas = txs.filter((t) => t.estado === 'sospechosa').length;
    const fraude = txs.filter((t) => t.estado === 'fraude').length;

    document.getElementById('kpi-total').textContent = data.count || 0;
    document.getElementById('kpi-sospechosas').textContent = sospechosas;
    document.getElementById('kpi-fraude').textContent = fraude;
    document.getElementById('last-update').textContent = `Actualizado: ${new Date().toLocaleTimeString()}`;
  } catch (error) {
    document.getElementById('last-update').textContent = 'Error al actualizar';
    console.error('Error consultando transacciones:', error);
  }
}

refreshTransactions();
setInterval(refreshTransactions, 2000);

const clearBtn = document.getElementById('clear-data-btn');
if (clearBtn) {
  clearBtn.addEventListener('click', async () => {
    const shouldClear = window.confirm('Se limpiaran las transacciones del simulador. Deseas continuar?');
    if (!shouldClear) {
      return;
    }

    clearBtn.disabled = true;
    try {
      const response = await fetch(CLEAR_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
      });

      if (!response.ok) {
        throw new Error('No se pudo limpiar la data del simulador');
      }

      await refreshTransactions();
      document.getElementById('last-update').textContent = `Datos limpiados: ${new Date().toLocaleTimeString()}`;
    } catch (error) {
      console.error('Error limpiando datos del simulador:', error);
      alert('No se pudieron limpiar los datos del simulador.');
    } finally {
      clearBtn.disabled = false;
    }
  });
}
