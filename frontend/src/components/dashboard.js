const Dashboard = {
  template: `
  <div>
    <el-row :gutter="20">
      <el-col :span="6">
        <el-card shadow="hover">
          <div style="text-align:center;padding:10px 0">
            <div style="font-size:14px;color:#909399;margin-bottom:8px">待排产订单</div>
            <div style="font-size:28px;font-weight:bold;color:#303133">{{ summary.pending_orders }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div style="text-align:center;padding:10px 0">
            <div style="font-size:14px;color:#909399;margin-bottom:8px">今日排产物料</div>
            <div style="font-size:28px;font-weight:bold;color:#303133">{{ summary.today_scheduled }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div style="text-align:center;padding:10px 0">
            <div style="font-size:14px;color:#909399;margin-bottom:8px">设备利用率</div>
            <div style="font-size:28px;font-weight:bold;color:#409EFF">{{ summary.equipment_utilization }}%</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div style="text-align:center;padding:10px 0">
            <div style="font-size:14px;color:#909399;margin-bottom:8px">按时交付率</div>
            <div style="font-size:28px;font-weight:bold;color:#67C23A">{{ summary.on_time_rate }}%</div>
          </div>
        </el-card>
      </el-col>
    </el-row>
    <el-card style="margin-top:20px" shadow="hover">
      <template #header><span>设备负荷概览</span></template>
      <div id="loadChart" style="height:350px"></div>
    </el-card>
  </div>`,
  setup() {
    const summary = Vue.reactive({ pending_orders: 0, today_scheduled: 0, equipment_utilization: 0, on_time_rate: 0 });
    Vue.onMounted(async () => {
      try {
        const res = await api.get('/dashboard/summary');
        Object.assign(summary, res.data);
        // 等待 DOM 渲染完成后再初始化图表
        await Vue.nextTick();
        const chartDom = document.getElementById('loadChart');
        if (!chartDom) {
          console.error('loadChart DOM 元素未找到');
          return;
        }
        const eqRes = await api.get('/equipment');
        const chart = echarts.init(chartDom);
        var eqList = Array.isArray(eqRes.data) ? eqRes.data : (eqRes.data.items || []);
        chart.setOption({
          tooltip: {}, grid: { left: 60, right: 20, top: 10, bottom: 30 },
          xAxis: { type: 'category', data: eqList.map(function(e) { return e.name; }), axisLabel: { rotate: 30 } },
          yAxis: { type: 'value', name: '负荷(%)', max: 100 },
          series: [{ type: 'bar', data: eqList.map(function() { return +(Math.random() * 50 + 30).toFixed(1); }), itemStyle: { color: '#409EFF', borderRadius: [4,4,0,0] } }]
        });
        window.addEventListener('resize', function() { chart.resize(); });
      } catch (e) {
        var msg = (e && e.message) ? e.message : String(e);
        api.post('/error-logs', {source:'frontend',module:'dashboard',error_type:'LoadError',error_message:msg}).catch(function(){});
        ElementPlus.ElMessage.error('加载仪表盘数据失败: ' + msg);
      }
    });
    return { summary };
  }
};
