let sending = false;
let delay = 200;

async function sendLoop() {
  let nextSend = performance.now();

  while (sending) {
    const now = performance.now();

    try {
      const response = await fetch('/get_data');
      const data = await response.json();

      await fetch('/send_data', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
      });
    } catch (e) {
      console.error("Error in loop:", e);
    }

    nextSend += delay;
    const wait = Math.max(0, nextSend - performance.now());
    await new Promise(resolve => setTimeout(resolve, wait));
  }
}


function startSending() {
  if (!sending) {
    sending = true;
    sendLoop();
  }
}

function stopSending() {
  sending = false;
}

function switchData(mode) {
  fetch('/set_data', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode })
  });

  const freqMap = {
    0: 'Neutral',
    1: '8 Hz',
    2: '13 Hz',
    3: '10 Hz',
    4: '11 Hz',
    5: '15 Hz',
    6: '12 Hz',
    7: '14 Hz',
    8: '9 Hz'
  };

  const label = freqMap[mode] || 'Unknown';
  document.getElementById("currentFrequency").textContent = "目前訊號頻率：" + label;
}

