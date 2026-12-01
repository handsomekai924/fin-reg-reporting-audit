<template>
  <div class="page">
    <div class="toolbar">
      <el-select v-model="templateId" placeholder="模板" class="template" @change="loadPeriods">
        <el-option
          v-for="item in templates"
          :key="item.id"
          :label="`${item.code} ${item.name}`"
          :value="item.id"
        />
      </el-select>
      <el-date-picker
        v-model="year"
        type="year"
        value-format="YYYY"
        placeholder="年份"
        class="year"
        @change="loadPeriods"
      />
      <el-select v-model="periodValue" placeholder="期次" class="period">
        <el-option
          v-for="item in periods"
          :key="item.period_value"
          :label="item.period_value"
          :value="item.period_value"
        />
      </el-select>
      <el-input v-model="orgCode" placeholder="机构" class="org" />
      <el-button type="primary" :disabled="!templateId || !periodValue" @click="generate">
        生成报表
      </el-button>
      <el-button @click="loadInstances">刷新</el-button>
    </div>

    <el-table v-loading="loading" :data="instances" border>
      <el-table-column prop="id" label="编号" width="70" />
      <el-table-column prop="template_code" label="模板" width="100" />
      <el-table-column prop="template_version" label="版本" width="70" />
      <el-table-column prop="period_value" label="期次" width="100" />
      <el-table-column prop="org_code" label="机构" min-width="130" />
      <el-table-column prop="status" label="状态" width="110" />
      <el-table-column label="生成时间" min-width="170">
        <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="90">
        <template #default="{ row }">
          <el-button link type="primary" @click="openDetail(row)">查看</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="detailVisible" title="报表明细" width="860px">
      <el-descriptions :column="3" border>
        <el-descriptions-item label="模板">{{ detail.template_code }}</el-descriptions-item>
        <el-descriptions-item label="期次">{{ detail.period_value }}</el-descriptions-item>
        <el-descriptions-item label="机构">{{ detail.org_code }}</el-descriptions-item>
      </el-descriptions>

      <el-table :data="detail.cells" border size="small" class="cells">
        <el-table-column prop="row_no" label="行" width="60" />
        <el-table-column prop="item_code" label="数据项" width="190" />
        <el-table-column prop="item_name" label="名称" min-width="160" />
        <el-table-column prop="value" label="数值" width="140" align="right" />
        <el-table-column prop="unit" label="单位" min-width="80" />
      </el-table>

      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'

import { listPeriods, listTemplates } from '../../api/template'
import * as api from '../../api/report'
import { formatDateTime } from '../../utils/datetime'

const templates = ref([])
const periods = ref([])
const instances = ref([])
const templateId = ref(null)
const periodValue = ref('')
const orgCode = ref('DEMO001')
const year = ref(String(new Date().getFullYear()))
const loading = ref(false)

const detailVisible = ref(false)
const detail = ref({ cells: [] })

async function loadTemplates() {
  try {
    const response = await listTemplates({ status: 'PUBLISHED' })
    templates.value = response.data
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function loadPeriods() {
  periodValue.value = ''
  periods.value = []
  if (!templateId.value) return
  try {
    const response = await listPeriods({ template_id: templateId.value, year: Number(year.value) })
    periods.value = response.data
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function loadInstances() {
  loading.value = true
  try {
    const response = await api.listReports()
    instances.value = response.data
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

async function generate() {
  loading.value = true
  try {
    await api.generateReport({
      template_id: templateId.value,
      period_value: periodValue.value,
      org_code: orgCode.value
    })
    await loadInstances()
    ElMessage.success('已生成')
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

async function openDetail(row) {
  try {
    const response = await api.getReport(row.id)
    detail.value = response.data
    detailVisible.value = true
  } catch (error) {
    ElMessage.error(error.message)
  }
}

onMounted(async () => {
  await loadTemplates()
  await loadInstances()
})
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

.template {
  width: 250px;
}

.period {
  width: 130px;
}

.year {
  width: 120px;
}

.org {
  width: 130px;
}

.cells {
  margin-top: 16px;
}
</style>
