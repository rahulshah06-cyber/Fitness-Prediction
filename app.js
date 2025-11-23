document.addEventListener('DOMContentLoaded', function(){
  document.querySelectorAll('.fade-in').forEach(function(el){
    setTimeout(function(){ el.classList.add('visible') }, 60);
  });

  document.querySelectorAll('a[href^="#"]').forEach(function(anchor){
    anchor.addEventListener('click', function(e){
      var target = document.querySelector(this.getAttribute('href'));
      if(target){
        e.preventDefault();
        target.scrollIntoView({behavior:'smooth',block:'start'});
      }
    });
  });

  var canvas = document.getElementById('scoreChart');
  if(canvas){
    var label = canvas.dataset.label || 'None';
    var confidence = parseFloat(canvas.dataset.confidence) || 0;
    var bmi = parseFloat(canvas.dataset.bmi) || 0;

    console.log('📊 Chart data - Label:', label, '| Confidence:', confidence + '%', '| BMI:', bmi);

    // Define colors for each fitness level (NO FIXED SCORES)
    var colorMap = {
      'Low': { color: '#22c55e', lightColor: '#86efac' },      // Green - Good fitness
      'Moderate': { color: '#eab308', lightColor: '#facc15' },  // Yellow - Average
      'High': { color: '#ef4444', lightColor: '#fca5a5' }       // Red - Needs improvement
    };
    
    var config = colorMap[label] || { color: '#9ca3af', lightColor: '#e5e7eb' };  // Gray - No data

    console.log('🎨 Chart config:', config, '| Dynamic Confidence:', confidence + '%');

    var ctx = canvas.getContext('2d');

    // Create the doughnut chart
    var chart = new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: ['Fitness Confidence', 'Remaining'],
        datasets: [{
          data: [confidence, 100 - confidence],
          backgroundColor: [config.color, config.lightColor],
          borderColor: ['#fff', '#fff'],
          borderWidth: 2,
          hoverOffset: 8
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: true,
        cutout: '70%',
        plugins: {
          legend: { 
            display: false 
          },
          tooltip: { 
            enabled: true,
            backgroundColor: 'rgba(0,0,0,0.8)',
            padding: 12,
            titleFont: { size: 14 },
            bodyFont: { size: 12 },
            callbacks: {
              label: function(context) {
                if(context.dataIndex === 0) {
                  return label + ' - ' + context.parsed + '%';
                }
              }
            }
          }
        }
      },
      // Add center text for the score percentage
      plugins: [{
        id: 'textCenter',
        beforeDatasetsDraw(chart) {
          const { width } = chart;
          const { height } = chart;
          const { ctx } = chart;

          ctx.restore();
          
          const fontSize = (height / 200).toFixed(2);
          ctx.font = `${fontSize}em sans-serif`;
          ctx.textBaseline = 'middle';
          ctx.fillStyle = config.color;

          const text = confidence + '%';
          const textX = Math.round((width - ctx.measureText(text).width) / 2);
          const textY = height / 2;

          ctx.fillText(text, textX, textY);
          ctx.save();
        }
      }]
    });

    console.log('✅ Chart rendered for:', label, 'with confidence:', confidence + '%');
  }
});
