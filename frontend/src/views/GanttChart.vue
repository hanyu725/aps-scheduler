<template>
  <div>
    <el-card>
      <template #header>
        <div style="display:flex;justify-content:space-between;align-items:center">
          <span>设备甘特图</span>
          <div class="legend">
            <span class="legend-item"><span class="legend-color" style="background:#67C23A"></span>已排产</span>
            <span class="legend-item"><span class="legend-color" style="background:#303133"></span>已锁定</span>
          </div>
        </div>
      </template>
      <div v-if="!hasData" class="empty-state">
        <el-empty description="暂无排产数据，请先执行排产计划" />
      </div>
      <div v-else ref="chartRef" style="height: 500px;"></div>
    </el-card>

    <!-- 任务详情对话框 -->
    <el-dialog v-model="dialog.visible" title="任务详情" width="420px">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="调度ID">{{ dialog.task.schedule_id }}</el-descriptions-item>
        <el-descriptions-item label="订单号">{{ dialog.task.orderNo }}</el-descriptions-item>
        <el-descriptions-item label="工序">{{ dialog.task.name }}</el-descriptions-item>
        <el-descriptions-item label="设备">{{ dialog.task.equipment }}</el-descriptions-item>
        <el-descriptions-item label="开始时间">{{ dialog.task.startStr }}</el-descriptions-item>
        <el-descriptions-item label="结束时间">{{ dialog.task.endStr }}</el-descriptions-item>
        <el-descriptions-item label="锁定状态">
          <span v-if="dialog.task.isLocked" style="color:#F56C6C;">已锁定</span>
          <span v-else style="color:#909399;">未锁定</span>
        </el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="dialog.visible = false">关闭</el-button>
        <el-button v-if="!dialog.task.isLocked" type="warning" @click="lockFromDialog">锁定</el-button>
        <el-button v-else type="info" @click="unlockFromDialog">解锁</el-button>
      </template>
    </el-dialog>

    <!-- 解锁确认 -->
    <el-dialog v-model="unlockConfirm.visible" title="确认解锁" width="400px">
      <p>解锁将释放设备资源，订单恢复已排产状态，确认解锁？</p>
      <template #footer>
        <el-button @click="unlockConfirm.visible = false">取消</el-button>
        <el-button type="danger" @click="confirmUnlockFromDialog">确认解锁</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { getGanttData, lockSchedule, unlockSchedule } from '../api'

const chartRef = ref(null)
const hasData = ref(false)
let chartInstance = null
let ganttTasks = []  // 保存 tasks 引用用于点击交互

const dialog = ref({
  visible: false,
  task: { schedule_id: '', orderNo: '', name: '', equipment: '', startStr: '', endStr: '', isLocked: false }
})

const unlockConfirm = ref({
  visible: false,
  scheduleId: null
})

const renderGantt = (data) => {
  if (!chartRef.value) return

  const equipmentNames = []
  const tasks = []

  data.forEach((item, idx) => {
    equipmentNames.push(item.equipment_name || '设备' + (idx + 1))
    if (item.tasks) {
      item.tasks.forEach(t => {
        tasks.push({
          scheduleId: t.schedule_id,
          equipmentIndex: idx,
          equipmentName: item.equipment_name,
          name: t.process_name || t.order_no,
          start: new Date(t.start_time).getTime(),
          end: new Date(t.end_time).getTime(),
          status: t.status || '待执行',
          orderNo: t.order_no || '',
          isLocked: t.is_locked
        })
      })
    }
  })

  ganttTasks = tasks

  if (!chartInstance) {
    chartInstance = echarts.init(chartRef.value)
    chartInstance.on('click', (params) => {
      if (params.componentType === 'series' && params.dataIndex !== undefined) {
        const task = ganttTasks[params.dataIndex]
        if (task) {
          dialog.value = {
            visible: true,
            task: {
              schedule_id: task.scheduleId,
              orderNo: task.orderNo,
              name: task.name,
              equipment: task.equipmentName,
              startStr: new Date(task.start).toLocaleString('zh-CN'),
              endStr: new Date(task.end).toLocaleString('zh-CN'),
              isLocked: task.isLocked
            }
          }
        }
      }
    })
  }

  const minTime = Math.min(...tasks.map(t => t.start))
  const maxTime = Math.max(...tasks.map(t => t.end))

  chartInstance.setOption({
    tooltip: {
      formatter: (params) => {
        const task = tasks[params.dataIndex]
        const startStr = new Date(task.start).toLocaleString('zh-CN')
        const endStr = new Date(task.end).toLocaleString('zh-CN')
        const lockTag = task.isLocked ? '🔒 已锁定' : '未锁定'
        return `${task.orderNo} - ${task.name}<br/>${startStr} ~ ${endStr}<br/>${lockTag}`
      }
    },
    grid: { left: 150, right: 30, top: 40, bottom: 30 },
    xAxis: {
      type: 'time',
      min: minTime,
      max: maxTime,
      axisLabel: { formatter: '{MM}-{dd} {HH}:{mm}' }
    },
    yAxis: {
      type: 'category',
      data: equipmentNames,
      axisLabel: { width: 130, overflow: 'truncate' }
    },
    series: [{
      type: 'custom',
      renderItem: (params, api) => {
        const task = tasks[api.dataIndex]
        const start = api.coord([task.start, task.equipmentIndex])
        const end = api.coord([task.end, task.equipmentIndex])
        const height = api.size([0, 1])[1] * 0.6
        const fillColor = task.isLocked ? '#303133' : '#67C23A'
        return {
          type: 'rect',
          shape: {
            x: start[0],
            y: start[1] - height / 2,
            width: Math.max(end[0] - start[0], 4),
            height: height
          },
          style: {
            fill: fillColor,
            stroke: '#fff',
            lineWidth: 1
          },
          styleEmphasis: {
            stroke: '#000',
            lineWidth: 2
          }
        }
      },
      encode: { x: [1, 2], y: 0 },
      data: tasks
    }]
  })
}

const fetchData = async () => {
  try {
    const res = await getGanttData()
    const data = res.data || []
    if (data.length === 0) {
      hasData.value = false
      return
    }
    hasData.value = true
    await nextTick()
    renderGantt(data)
  } catch {
    ElMessage.error('获取甘特图数据失败')
    hasData.value = false
  }
}

const lockFromDialog = async () => {
  try {
    await lockSchedule([dialog.value.task.schedule_id])
    ElMessage.success('已锁定')
    dialog.value.visible = false
    fetchData()
  } catch { ElMessage.error('锁定失败') }
}

const unlockFromDialog = () => {
  unlockConfirm.value = { visible: true, scheduleId: dialog.value.task.schedule_id }
}

const confirmUnlockFromDialog = async () => {
  try {
    await unlockSchedule([unlockConfirm.value.scheduleId], true)
    ElMessage.success('已解锁')
    unlockConfirm.value.visible = false
    dialog.value.visible = false
    fetchData()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '解锁失败')
  }
}

onMounted(fetchData)

onBeforeUnmount(() => {
  chartInstance?.dispose()
})
</script>

<style scoped>
.empty-state {
  padding: 40px 0;
}
.legend {
  display: flex;
  align-items: center;
  gap: 16px;
  font-size: 13px;
}
.legend-item {
  display: flex;
  align-items: center;
  gap: 4px;
}
.legend-color {
  display: inline-block;
  width: 14px;
  height: 14px;
  border-radius: 2px;
}
</style>
