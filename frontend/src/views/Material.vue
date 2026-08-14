<template>
  <div>
    <el-card>
      <div class="toolbar">
        <el-button type="primary" @click="handleAdd">新增物料</el-button>
      </div>
      <el-table :data="tableData" border stripe :row-class-name="rowClassName">
        <el-table-column prop="code" label="编号" width="100" />
        <el-table-column prop="name" label="名称" width="150" />
        <el-table-column prop="unit" label="单位" width="80" />
        <el-table-column prop="stock" label="库存量" width="100" />
        <el-table-column prop="safety_stock" label="安全库存" width="100" />
        <el-table-column prop="min_batch" label="最小批量" width="100" />
        <el-table-column prop="max_batch" label="最大批量" width="100" />
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="handleEdit(row)">编辑</el-button>
            <el-popconfirm title="确定删除该物料吗？" @confirm="handleDelete(row)">
              <template #reference>
                <el-button size="small" type="danger">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑物料' : '新增物料'" width="500px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="编号">
          <el-input v-model="form.code" />
        </el-form-item>
        <el-form-item label="名称">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="单位">
          <el-input v-model="form.unit" />
        </el-form-item>
        <el-form-item label="库存量">
          <el-input-number v-model="form.stock" :min="0" />
        </el-form-item>
        <el-form-item label="安全库存">
          <el-input-number v-model="form.safety_stock" :min="0" />
        </el-form-item>
        <el-form-item label="最小批量">
          <el-input-number v-model="form.min_batch" :min="0" />
        </el-form-item>
        <el-form-item label="最大批量">
          <el-input-number v-model="form.max_batch" :min="0" />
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
import { getMaterials, createMaterial, updateMaterial, deleteMaterial } from '../api'

const tableData = ref([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const form = reactive({ code: '', name: '', unit: '', stock: 0, safety_stock: 0, min_batch: 0, max_batch: 0 })
let editId = null

const rowClassName = ({ row }) => {
  if (row.stock < row.safety_stock) return 'warning-row'
  return ''
}

const fetchData = async () => {
  try {
    const res = await getMaterials()
    tableData.value = res.data || []
  } catch { ElMessage.error('获取物料列表失败') }
}

const handleAdd = () => {
  isEdit.value = false
  editId = null
  Object.assign(form, { code: '', name: '', unit: '', stock: 0, safety_stock: 0, min_batch: 0, max_batch: 0 })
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
      await updateMaterial({ ...form, id: editId })
      ElMessage.success('更新成功')
    } else {
      await createMaterial(form)
      ElMessage.success('添加成功')
    }
    dialogVisible.value = false
    fetchData()
  } catch { ElMessage.error('操作失败') }
}

const handleDelete = async (row) => {
  try {
    await deleteMaterial(row.id)
    ElMessage.success('删除成功')
    fetchData()
  } catch { ElMessage.error('删除失败') }
}

onMounted(fetchData)
</script>

<style scoped>
.toolbar {
  margin-bottom: 16px;
}
:deep(.warning-row) {
  background-color: #fef0f0 !important;
}
</style>
