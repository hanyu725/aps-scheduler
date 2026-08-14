<template>
  <div>
    <el-row :gutter="20" class="stat-row">
      <el-col :span="6">
        <el-card>
          <el-statistic title="待排产订单数" :value="summary.pending_orders || 0" />
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <el-statistic title="今日排产物料数" :value="summary.today_materials || 0" />
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <el-statistic title="设备利用率(%)" :value="summary.utilization || 0" :precision="1" suffix="%" />
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <el-statistic title="按时交付率(%)" :value="summary.delivery_rate || 0" :precision="1" suffix="%" />
        </el-card>
      </el-col>
    </el-row>

    <el-card class="chart-card">
      <template #header><span>设备负荷</span></template>
      <div ref="chartRef" style="height: 400px;"></div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onBeforeUnmount } from 'vue'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { getDashboardSummary, getEquipment } from '../api'

const summary = reactive({
  pending_orders: 0,
  today_materials: 0,
  utilization: 0,
  delivery_rate: 0
})

const chartRef = ref(null)
let chartInstance = null

onMounted(async () => {
  try {
    const res = await getDashboardSummary()
    if (res.data) {
      Object.assign(summary, res.data)
    }
  } catch (e) {
    ElMessage.error('获取仪表盘数据失败')
  }

  try {
    const equipRes = await getEquipment()
    const equipmentList = equipRes.data || []
    if (chartRef.value) {
      chartInstance = echarts.init(chartRef.value)
      chartInstance.setOption({
        tooltip: { trigger: 'axis' },
        xAxis: {
          type: 'category',
          data: equipmentList.map(e => e.name || e.equipment_name || '')
        },
        yAxis: { type: 'value', name: '负荷(%)' },
        series: [{
          type: 'bar',
          data: equipmentList.map(e => e.load || e.utilization || 0),
          itemStyle: { color: '#409EFF' }
        }]
      })
    }
  } catch (e) {
    ElMessage.error('获取设备负荷数据失败')
  }
})

onBeforeUnmount(() => {
  chartInstance?.dispose()
})
</script>

<style scoped>
.stat-row {
  margin-bottom: 20px;
}
.chart-card {
  margin-top: 0;
}
</style>
