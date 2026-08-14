<template>
  <div>
    <el-card>
      <div class="toolbar">
        <el-button type="primary" :loading="running" @click="handleRun">执行排产</el-button>
        <el-button type="warning" :disabled="selectedIds.length === 0" @click="handleLockSelected">锁定选中</el-button>
        <el-button type="info" :disabled="selectedIds.length === 0" @click="handleUnlockSelected">解锁选中</el-button>
        <el-button type="success" @click="handleLockAll">全部锁定</el-button>
        <el-button type="danger" @click="handleUnlockAll">全部解锁</el-button>
        <el-tag style="margin-left: 16px" type="info">共 {{ tableData.length }} 条，已锁定 {{ lockedCount }} 条</el-tag>
      </div>
      <el-table :data="tableData" border stripe @selection-change="handleSelectionChange" ref="tableRef">
        <el-table-column type="selection" width="50" />
        <el-table-column prop="order_no" label="订单号" width="140" />
        <el-table-column prop="product_name" label="产品名称" width="140" />
        <el-table-column prop="process_name" label="工序" width="120" />
        <el-table-column prop="equipment_name" label="设备" width="150" />
        <el-table-column prop="start_time" label="开始时间" width="180" />
        <el-table-column prop="end_time" label="结束时间" width="180" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === '进行中' ? 'warning' : row.status === '已完成' ? 'success' : 'info'">
              {{ row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="锁定状态" width="110">
          <template #default="{ row }">
            <span v-if="row.is_locked" style="color: #F56C6C;">
              <el-icon><Lock /></el-icon> 已锁定
            </span>
            <span v-else style="color: #909399;">未锁定</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button v-if="!row.is_locked" type="warning" size="small" @click="handleLockRow(row)">锁定</el-button>
            <el-button v-else type="info" size="small" @click="handleUnlockRow(row)">解锁</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 解锁确认对话框 -->
    <el-dialog v-model="unlockDialog.visible" title="确认解锁" width="420px">
      <p>{{ unlockDialog.message }}</p>
      <template #footer>
        <el-button @click="unlockDialog.visible = false">取消</el-button>
        <el-button type="danger" @click="confirmUnlock">确认解锁</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Lock } from '@element-plus/icons-vue'
import { getScheduleResults, runSchedule, lockSchedule, unlockSchedule } from '../api'

const tableData = ref([])
const selectedIds = ref([])
const running = ref(false)
const tableRef = ref(null)

const unlockDialog = ref({
  visible: false,
  ids: [],
  message: ''
})

const lockedCount = computed(() => tableData.value.filter(r => r.is_locked).length)

const fetchData = async () => {
  try {
    const res = await getScheduleResults()
    tableData.value = res.data || []
  } catch { ElMessage.error('获取排产结果失败') }
}

const handleSelectionChange = (rows) => {
  selectedIds.value = rows.map(r => r.id)
}

const handleRun = async () => {
  running.value = true
  try {
    await runSchedule()
    ElMessage.success('排产执行完成')
    fetchData()
  } catch { ElMessage.error('排产执行失败') }
  finally { running.value = false }
}

const handleLockSelected = async () => {
  if (selectedIds.value.length === 0) return
  try {
    const res = await lockSchedule(selectedIds.value)
    ElMessage.success(`已锁定 ${res.data.locked_count} 条记录`)
    fetchData()
  } catch { ElMessage.error('锁定失败') }
}

const handleUnlockSelected = async () => {
  if (selectedIds.value.length === 0) return
  unlockDialog.value = {
    visible: true,
    ids: [...selectedIds.value],
    message: '解锁将释放设备资源，订单恢复已排产状态，确认解锁？'
  }
}

const handleLockAll = async () => {
  const allIds = tableData.value.filter(r => !r.is_locked).map(r => r.id)
  if (allIds.length === 0) { ElMessage.info('没有可锁定的记录'); return }
  try {
    const res = await lockSchedule(allIds)
    ElMessage.success(`已锁定 ${res.data.locked_count} 条记录`)
    fetchData()
  } catch { ElMessage.error('锁定失败') }
}

const handleUnlockAll = async () => {
  const allLocked = tableData.value.filter(r => r.is_locked).map(r => r.id)
  if (allLocked.length === 0) { ElMessage.info('没有可解锁的记录'); return }
  unlockDialog.value = {
    visible: true,
    ids: allLocked,
    message: `解锁全部 ${allLocked.length} 条已锁定记录，将释放设备资源，订单恢复已排产状态，确认解锁？`
  }
}

const handleLockRow = async (row) => {
  try {
    const res = await lockSchedule([row.id])
    ElMessage.success('已锁定')
    fetchData()
  } catch { ElMessage.error('锁定失败') }
}

const handleUnlockRow = async (row) => {
  unlockDialog.value = {
    visible: true,
    ids: [row.id],
    message: '解锁将释放设备资源，订单恢复已排产状态，确认解锁？'
  }
}

const confirmUnlock = async () => {
  try {
    const res = await unlockSchedule(unlockDialog.value.ids, true)
    ElMessage.success(`已解锁 ${res.data.unlocked_count} 条记录`)
    unlockDialog.value.visible = false
    fetchData()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '解锁失败')
  }
}

onMounted(fetchData)
</script>

<style scoped>
.toolbar {
  margin-bottom: 16px;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}
</style>
