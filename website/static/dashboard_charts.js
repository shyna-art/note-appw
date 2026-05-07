function createDoughnutChart(id, present, late, absent) {
  const ctx = document.getElementById(id).getContext('2d');
  return new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: ['Present', 'Late', 'Absent'],
      datasets: [{
        data: [present, late, absent],
        backgroundColor: ['#28a745', '#ffc107', '#dc3545'],
        borderColor: '#fff',
        borderWidth: 2,
        hoverOffset: 10
      }]
    },
    options: {
      plugins: {
        legend: { position: 'bottom', labels: { padding: 20 } },
        tooltip: { enabled: true }
      },
      cutout: '70%',
      responsive: true,
      maintainAspectRatio: false
    }
  });
}

// Daily Chart
const dailyChart = createDoughnutChart(
  'dailyChart',
  parseInt(document.getElementById('dailyData').dataset.present),
  parseInt(document.getElementById('dailyData').dataset.late),
  parseInt(document.getElementById('dailyData').dataset.absent)
);

// Weekly Chart
const weeklyChart = createDoughnutChart(
  'weeklyChart',
  parseInt(document.getElementById('weeklyData').dataset.present),
  parseInt(document.getElementById('weeklyData').dataset.late),
  parseInt(document.getElementById('weeklyData').dataset.absent)
);
