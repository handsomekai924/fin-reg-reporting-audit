<template>
  <div class="page">
    <div class="toolbar">
      <el-select v-model="templateId" placeholder="模板" class="template" @change="load">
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
      />
      <el-button @click="load">查询</el-button>
      <el-button type="primary" :disabled="!templateId" @click="generate">生成期次</el-button>
    </div>

    <el-table v-loading="loading" :data="periods" border>
      <el-table-column prop="period_value" label="期次" width="120" />
      <el-table-column prop="period_type" label="周期" min-width="120">
        <template #default="{ row }">{{ FREQUENCY_LABELS[row.period_type] }}</template>
      </el-table-column>
      <el-table-column prop="start_date" label="开始日期" min-width="120" />
      <el-table-column prop="end_date" label="结束日期" min-width="120" />
      <el-table-column prop="deadline" label="截止日期" min-width="120" />
      <el-table-column prop="status" label="状态" width="90" />
    </el-table>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'

import * as api from '../../api/template'

const FREQUENCY_LABELS = {
  MONTHLY: '月报',
  QUARTERLY: '季报',
  SEMIANNUAL: '半年报',
  YEARLY: '年报'
}

const templates = ref([])
const templateId = ref(null)
const year = ref(String(new Date().getFullYear()))
const periods = ref([])
const loading = ref(false)

async function loadTemplates() {
  try {
    const response = await api.listTemplates({ status: 'PUBLISHED' })
    templates.value = response.data
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function load() {
  if (!templateId.value) {
    periods.value = []
    return
  }
  loading.value = true
  try {
    const response = await api.listPeriods({
      template_id: templateId.value,
      year: Number(year.value)
    })
    periods.value = response.data
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

async function generate() {
  try {
    const response = await api.generatePeriods(templateId.value, Number(year.value))
    const { created, skipped } = response.data
    ElMessage.success(`新增 ${created} 个，跳过 ${skipped} 个`)
    await load()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

onMounted(loadTemplates)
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
  width: 260px;
}

.year {
  width: 120px;
}
</style>
