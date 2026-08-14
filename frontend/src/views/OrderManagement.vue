<template>
  <div>
    <el-card>
      <div class="toolbar">
        <el-select v-model="statusFilter" placeholder="按状态筛选" clearable style="width:200px;margin-right:12px" @change="fetchData">
          <el-option label="待排产" value="待排产" />
          <el-option label="已排产" value="已排产" />
          <el-option label="生产中" value="生产中" />
          <el-option label="已完成" value="已完成" />
        </el-select>
        <el-button type="primary" @click="handleAdd">新增订单</el-button>
        <el-button type="success" @click="handleRunSchedule" style="margin-left:12px">提交排产</el-button>
      </div>
      <el-table :data="tableData" border stripe>
        <el-table-column prop="order_no" label="订单号" width="140" />
        <el-table-column prop="product_name" label="产品名称" width="150" />
        <el-table-column prop="quantity" label="数量" width="80" />
        <el-table-column prop="delivery_date" label="交期" width="120" />
        <el-table-column prop="priority" label="优先级" width="80">
          <template #default="{ row }">
            <el-tag :type="row.priority <= 3 ? 'danger' : row.priority <= 6 ? 'warning' : 'info'">
              {{ row.priority }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="customer_level" label="客户等级" width="100" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === '已完成' ? 'success' : row.status === '生产中' ? 'warning' : 'info'">
              {{ row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="handleEdit(row)">编辑</el-button>
            <el-popconfirm title="确定删除该订单吗？" @confirm="handleDelete(row)">
              <template #reference>
                <el-button size="small" type="danger">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑订单' : '新增订单'" width="500px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="订单号">
          <el-input v-model="form.order_no" />
        </el-form-item>
        <el-form-item label="产品名称">
          <el-input v-model="form.product_name" />
        </el-form-item>
        <el-form-item label="数量">
          <el-input-number v-model="form.quantity" :min="1" />
        </el-form-item>
        <el-form-item label="交期">
          <el-date-picker v-model="form.delivery_date" type="date" value-format="YYYY-MM-DD" style="width:100%" />
        </el-form-item>
        <el-form-item label="优先级">
          <el-input-number v-model="form.priority" :min="1" :max="10" />
        </el-form-item>
        <el-form-item label="客户等级">
          <el-select v-model="form.customer_level" style="width:100%">
            <el-option label="A" value="A" />
            <el-option label="B" value="B" />
            <el-option label="C" value="C" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="form.status" style="width:100%">
            <el-option label="待排产" value="待排产" />
            <el-option label="已排产" value="已排产" />
            <el-option label="生产中" value="生产中" />
            <el-option label="已完成" value="已完成" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getOrders, createOrder, updateOrder, deleteOrder, runSchedule } from '../api'

const tableData = ref([])
const statusFilter = ref('')
const dialogVisible = ref(false)
const isEdit = ref(false)
const form = reactive({ order_no: '', product_name: '', quantity: 1, delivery_date: '', priority: 5, customer_level: 'B', status: '待排产' })
let editId = null

const fetchData = async () => {
  try {
    const params = {}
    if (statusFilter.value) params.status = statusFilter.value
    const res = await getOrders(params)
    tableData.value = res.data || []
  } catch { ElMessage.error('获取订单列表失败') }
}

const handleAdd = () => {
  isEdit.value = false
  editId = null
  Object.assign(form, { order_no: '', product_name: '', quantity: 1, delivery_date: '', priority: 5, customer_level: 'B', status: '待排产' })
  dialogVisible.value = true
}

const handleEdit = (row) => {
  isEdit.value = true
  editId = row.id
  Object.assign(form, row)
  dialogVisible.value = true
}

const handleSave = async () => {
  try {
    if (isEdit.value) {
      await updateOrder({ ...form, id: editId })
      ElMessage.success('更新成功')
    } else {
      await createOrder(form)
      ElMessage.success('添加成功')
    }
    dialogVisible.value = false
    fetchData()
  } catch { ElMessage.error('操作失败') }
}

const handleDelete = async (row) => {
  try {
    await deleteOrder(row.id)
    ElMessage.success('删除成功')
    fetchData()
  } catch { ElMessage.error('删除失败') }
}

const handleRunSchedule = async () => {
  try {
    await runSchedule()
    ElMessage.success('排产任务已提交')
    fetchData()
  } catch { ElMessage.error('排产执行失败') }
}

onMounted(fetchData)
</script>

<style scoped>
.toolbar {
  margin-bottom: 16px;
  display: flex;
  align-items: center;
}
</style>
