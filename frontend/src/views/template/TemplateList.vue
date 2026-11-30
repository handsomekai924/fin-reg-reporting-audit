<template>
  <div class="page">
    <div class="toolbar">
      <el-input
        v-model="keyword"
        placeholder="编码或名称"
        clearable
        class="search"
        @keyup.enter="load"
      />
      <el-select v-model="status" clearable placeholder="状态" class="status">
        <el-option
          v-for="item in STATUS_OPTIONS"
          :key="item.value"
          :label="item.label"
          :value="item.value"
        />
      </el-select>
      <el-button @click="load">查询</el-button>
      <el-button type="primary" @click="openCreate">新建模板</el-button>
    </div>

    <el-table v-loading="loading" :data="templates" border>
      <el-table-column prop="code" label="编码" width="110" />
      <el-table-column prop="name" label="名称" min-width="180" />
      <el-table-column label="频率" min-width="100">
        <template #default="{ row }">{{ FREQUENCY_LABELS[row.frequency] }}</template>
      </el-table-column>
      <el-table-column prop="version" label="版本" width="70" />
      <el-table-column label="状态" width="95">
        <template #default="{ row }">
          <el-tag :type="STATUS_TYPES[row.status]" size="small">
            {{ STATUS_LABELS[row.status] }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="effective_from" label="生效日期" min-width="120" />
      <el-table-column label="操作" width="230">
        <template #default="{ row }">
          <el-button link type="primary" @click="openDetail(row)">
            {{ row.status === 'DRAFT' ? '编辑' : '查看' }}
          </el-button>
          <el-button v-if="row.status === 'DRAFT'" link type="primary" @click="publish(row)">
            发布
          </el-button>
          <el-button v-if="row.status === 'PUBLISHED'" link type="primary" @click="clone(row)">
            升版
          </el-button>
          <el-button v-if="row.status === 'DRAFT'" link type="danger" @click="remove(row)">
            删除
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="createVisible" title="新建模板" width="520px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="编码" required>
          <el-input v-model="form.code" maxlength="32" />
        </el-form-item>
        <el-form-item label="名称" required>
          <el-input v-model="form.name" maxlength="128" />
        </el-form-item>
        <el-form-item label="监管条线">
          <el-input v-model="form.regulator" maxlength="64" />
        </el-form-item>
        <el-form-item label="报送频率">
          <el-select v-model="form.frequency" class="full">
            <el-option
              v-for="item in FREQUENCY_OPTIONS"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="生效日期">
          <el-date-picker
            v-model="form.effective_from"
            type="date"
            value-format="YYYY-MM-DD"
            class="full"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveCreate">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="detailVisible" :title="detailTitle" width="960px">
      <el-descriptions :column="3" border>
        <el-descriptions-item label="编码">{{ detail.code }}</el-descriptions-item>
        <el-descriptions-item label="版本">{{ detail.version }}</el-descriptions-item>
        <el-descriptions-item label="状态">{{ STATUS_LABELS[detail.status] }}</el-descriptions-item>
        <el-descriptions-item label="名称">{{ detail.name }}</el-descriptions-item>
        <el-descriptions-item label="频率">{{ FREQUENCY_LABELS[detail.frequency] }}</el-descriptions-item>
        <el-descriptions-item label="生效日期">{{ detail.effective_from || '' }}</el-descriptions-item>
        <el-descriptions-item label="监管条线" :span="3">{{ detail.regulator || '' }}</el-descriptions-item>
      </el-descriptions>

      <div class="section">
        <span class="section-title">数据项</span>
        <el-button v-if="isDraft" size="small" type="primary" @click="openItem(null)">
          添加数据项
        </el-button>
      </div>

      <el-table :data="detail.items" border size="small">
        <el-table-column prop="item_code" label="编码" width="150" />
        <el-table-column prop="name" label="名称" min-width="150" />
        <el-table-column prop="data_type" label="类型" min-width="100" />
        <el-table-column prop="unit" label="单位" min-width="80" />
        <el-table-column label="必填" width="60">
          <template #default="{ row }">{{ row.required ? '是' : '否' }}</template>
        </el-table-column>
        <el-table-column prop="sort_order" label="排序" width="60" />
        <el-table-column v-if="isDraft" label="操作" width="130">
          <template #default="{ row }">
            <el-button link type="primary" @click="openItem(row)">编辑</el-button>
            <el-button link type="danger" @click="removeItem(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="itemVisible"
      :title="itemForm.id ? '编辑数据项' : '新增数据项'"
      width="680px"
    >
      <el-form :model="itemForm" label-width="100px">
        <el-form-item label="编码" required>
          <el-input v-model="itemForm.item_code" maxlength="64" />
        </el-form-item>
        <el-form-item label="名称" required>
          <el-input v-model="itemForm.name" maxlength="128" />
        </el-form-item>
        <el-form-item label="数据类型">
          <el-select v-model="itemForm.data_type" class="full">
            <el-option v-for="item in DATA_TYPES" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item label="单位">
          <el-input v-model="itemForm.unit" maxlength="16" />
        </el-form-item>
        <el-form-item label="必填">
          <el-switch v-model="itemForm.required" />
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="itemForm.sort_order" :min="0" />
        </el-form-item>
        <el-form-item label="生效日期">
          <el-date-picker
            v-model="itemForm.effective_from"
            type="date"
            value-format="YYYY-MM-DD"
            class="full"
          />
        </el-form-item>
        <el-form-item label="口径">
          <el-input v-model="itemForm.caliber" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="公式">
          <el-input v-model="itemForm.formula" />
        </el-form-item>
        <el-form-item label="来源表">
          <el-input v-model="itemForm.source_table" maxlength="64" />
        </el-form-item>
        <el-form-item label="来源字段">
          <el-input v-model="itemForm.source_field" maxlength="64" />
        </el-form-item>
        <el-form-item label="过滤条件">
          <el-input v-model="itemForm.source_filter" maxlength="255" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="itemVisible = false">取消</el-button>
        <el-button type="primary" :loading="savingItem" @click="saveItem">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import * as api from '../../api/template'

const FREQUENCY_OPTIONS = [
  { value: 'MONTHLY', label: '月报' },
  { value: 'QUARTERLY', label: '季报' },
  { value: 'SEMIANNUAL', label: '半年报' },
  { value: 'YEARLY', label: '年报' }
]
const FREQUENCY_LABELS = Object.fromEntries(
  FREQUENCY_OPTIONS.map((item) => [item.value, item.label])
)
const STATUS_OPTIONS = [
  { value: 'DRAFT', label: '草稿' },
  { value: 'PUBLISHED', label: '已发布' },
  { value: 'DEPRECATED', label: '已停用' }
]
const STATUS_LABELS = Object.fromEntries(
  STATUS_OPTIONS.map((item) => [item.value, item.label])
)
const STATUS_TYPES = { DRAFT: 'info', PUBLISHED: 'success', DEPRECATED: 'warning' }
const DATA_TYPES = ['DECIMAL', 'INTEGER', 'STRING', 'DATE', 'BOOLEAN']

const templates = ref([])
const loading = ref(false)
const keyword = ref('')
const status = ref('')

const createVisible = ref(false)
const saving = ref(false)
const form = reactive({
  code: '',
  name: '',
  regulator: '',
  frequency: 'MONTHLY',
  effective_from: null
})

const detailVisible = ref(false)
const detail = ref({ items: [] })
const isDraft = computed(() => detail.value.status === 'DRAFT')
const detailTitle = computed(() => (isDraft.value ? '编辑模板' : '模板详情'))

const itemVisible = ref(false)
const savingItem = ref(false)
const itemForm = reactive({
  id: null,
  item_code: '',
  name: '',
  data_type: 'DECIMAL',
  unit: '',
  required: false,
  sort_order: 0,
  effective_from: null,
  caliber: '',
  formula: '',
  source_table: '',
  source_field: '',
  source_filter: ''
})

async function load() {
  loading.value = true
  try {
    const response = await api.listTemplates({
      keyword: keyword.value || undefined,
      status: status.value || undefined
    })
    templates.value = response.data
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

function openCreate() {
  Object.assign(form, {
    code: '',
    name: '',
    regulator: '',
    frequency: 'MONTHLY',
    effective_from: null
  })
  createVisible.value = true
}

async function saveCreate() {
  if (!form.code.trim() || !form.name.trim()) {
    ElMessage.error('编码和名称不能为空')
    return
  }
  saving.value = true
  try {
    await api.createTemplate({ ...form })
    createVisible.value = false
    await load()
    ElMessage.success('已创建')
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    saving.value = false
  }
}

async function openDetail(row) {
  try {
    const response = await api.getTemplate(row.id)
    detail.value = response.data
    detailVisible.value = true
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function refreshDetail() {
  const response = await api.getTemplate(detail.value.id)
  detail.value = response.data
}

async function publish(row) {
  try {
    await ElMessageBox.confirm(`发布模板 ${row.code} 后不可修改`, '发布确认', {
      type: 'warning'
    })
    await api.publishTemplate(row.id)
    await load()
    ElMessage.success('已发布')
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error.message || '操作失败')
  }
}

async function clone(row) {
  try {
    await api.cloneTemplate(row.id)
    await load()
    ElMessage.success('已生成新版本草稿')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`删除草稿 ${row.code}`, '删除确认', { type: 'warning' })
    await api.deleteTemplate(row.id)
    await load()
    ElMessage.success('已删除')
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error.message || '操作失败')
  }
}

function openItem(row) {
  Object.assign(itemForm, {
    id: null,
    item_code: '',
    name: '',
    data_type: 'DECIMAL',
    unit: '',
    required: false,
    sort_order: 0,
    effective_from: null,
    caliber: '',
    formula: '',
    source_table: '',
    source_field: '',
    source_filter: ''
  })
  if (row) {
    Object.assign(itemForm, {
      id: row.id,
      item_code: row.item_code,
      name: row.name,
      data_type: row.data_type,
      unit: row.unit,
      required: row.required,
      sort_order: row.sort_order,
      effective_from: row.effective_from,
      caliber: row.caliber,
      formula: row.formula,
      source_table: row.source_table,
      source_field: row.source_field,
      source_filter: row.source_filter
    })
  }
  itemVisible.value = true
}

async function saveItem() {
  if (!itemForm.item_code.trim() || !itemForm.name.trim()) {
    ElMessage.error('编码和名称不能为空')
    return
  }
  savingItem.value = true
  const payload = {
    item_code: itemForm.item_code,
    name: itemForm.name,
    data_type: itemForm.data_type,
    unit: itemForm.unit,
    required: itemForm.required,
    sort_order: itemForm.sort_order,
    effective_from: itemForm.effective_from,
    caliber: itemForm.caliber,
    formula: itemForm.formula,
    source_table: itemForm.source_table,
    source_field: itemForm.source_field,
    source_filter: itemForm.source_filter
  }
  try {
    if (itemForm.id) {
      await api.updateItem(detail.value.id, itemForm.id, payload)
    } else {
      await api.addItem(detail.value.id, payload)
    }
    itemVisible.value = false
    await refreshDetail()
    ElMessage.success('已保存')
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    savingItem.value = false
  }
}

async function removeItem(row) {
  try {
    await ElMessageBox.confirm(`删除数据项 ${row.item_code}`, '删除确认', {
      type: 'warning'
    })
    await api.deleteItem(detail.value.id, row.id)
    await refreshDetail()
    ElMessage.success('已删除')
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error.message || '操作失败')
  }
}

onMounted(load)
</script>

<style scoped>
.page {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
}

.search {
  width: 220px;
}

.status {
  width: 120px;
}

.full {
  width: 100%;
}

.section {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 18px 0 8px;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}
</style>
