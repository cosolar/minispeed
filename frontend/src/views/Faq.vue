<template>
  <div>
    <PageHero
      eyebrow="常见问题"
      title="你可能想知道的几件事"
      subtitle="关于提取码、有效期、加密与自托管部署，这里给出直接的回答。"
    />

    <div class="container narrow">
      <el-collapse v-model="active" accordion class="faq">
        <el-collapse-item v-for="(item, index) in items" :key="index" :name="String(index)">
          <template #title>
            <span class="q">{{ item.q }}</span>
          </template>
          <p class="a">{{ item.a }}</p>
        </el-collapse-item>
      </el-collapse>

      <div class="surface contact">
        <div>
          <h3>没有找到答案？</h3>
          <p>可以在 GitHub 仓库提交 Issue，或查看部署文档与接口说明。</p>
        </div>
        <a
          class="btn-grad"
          href="https://github.com/cosolar/minispeed"
          target="_blank"
          rel="noopener"
        >
          前往 GitHub <el-icon><Right /></el-icon>
        </a>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import PageHero from '@/components/PageHero.vue'

const active = ref('0')
const items = [
  {
    q: '提取码是怎么生成的？会重复吗？',
    a: '提取码从去掉 0/O/1/I 的 32 个字符中随机生成 6 位，服务端会做唯一性校验，重复时自动重新生成。数据库只保存 HMAC 索引和密文，不保存明文提取码。'
  },
  {
    q: '文件真的加密了吗？管理员能看到内容吗？',
    a: '文件在写入磁盘前会使用 AES-256-GCM 分块加密，每个文件有独立的随机密钥，密钥再由主密钥包裹后保存。磁盘上只有密文；取件时由服务端流式解密，因此管理员在系统层面具备解密能力，请自行做好服务器权限管理。'
  },
  {
    q: '分享什么时候会被销毁？',
    a: '到达设定的有效期，或取件次数用尽时销毁。文件类分享在次数用尽时，下载响应结束后立即释放密文；定时清理任务也会定期扫描过期内容。文本分享在最后一次取件后标记为已用尽。'
  },
  {
    q: '为什么下载链接只有 5 分钟有效期？',
    a: '提取成功后会签发一张短时效下载票据，避免把真实文件路径暴露在链接中。票据过期后重新输入提取码即可再次获取，不影响分享本身的有效期。'
  },
  {
    q: '支持多大的文件？',
    a: '单文件上限可在后台「系统设置」中调整，默认 10 GB。前端按 4 MB 分片上传，弱网或中断后可以继续未完成的分片。'
  },
  {
    q: '可以切换成 MySQL 吗？',
    a: '可以。通过环境变量 MINISPEED_DATABASE_URL 指定 SQLAlchemy 连接串，例如 mysql+pymysql://user:pass@mysql:3306/minispeed?charset=utf8mb4，docker-compose 中已提供 MySQL 配置示例。'
  },
  {
    q: '如何部署到自己的服务器？',
    a: '推荐使用 Docker Compose：克隆仓库后执行 docker compose up -d，访问 8080 端口即可。首次启动会自动创建管理员账号，初始密码通过 MINISPEED_ADMIN_PASSWORD 指定，登录后请立即修改。'
  },
  {
    q: '提取码被暴力尝试怎么办？',
    a: '系统按 IP 统计提取失败次数，超过阈值后会锁定一段时间，并记录到安全审计。你可以在后台调整允许的失败次数与锁定时长。'
  },
  {
    q: '可以关闭访客上传或加访问口令吗？',
    a: '可以。后台支持关闭访客上传、设置全局上传口令、限制单 IP 每小时上传次数，以及配置存储配额。'
  }
]
</script>

<style scoped>
.narrow {
  max-width: 860px;
  padding: 40px 0 10px;
}

.faq {
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  background: var(--card);
  padding: 6px 24px;
  overflow: hidden;
}

.faq :deep(.el-collapse-item__header) {
  height: auto;
  min-height: 58px;
  padding: 15px 0;
  font-size: 14.5px;
  font-weight: 500;
  color: var(--ink-800);
  line-height: 1.6;
  background: transparent;
}

.faq :deep(.el-collapse-item__wrap) {
  background: transparent;
}

.faq :deep(.el-collapse-item__content) {
  padding-bottom: 18px;
}

.q {
  padding-right: 12px;
}

.a {
  font-size: 13.5px;
  line-height: 1.95;
  color: var(--ink-500);
}

.contact {
  margin-top: 22px;
  padding: 26px 28px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  flex-wrap: wrap;
  background: var(--grad-brand-soft);
}

.contact h3 {
  font-size: 16px;
}

.contact p {
  margin-top: 6px;
  font-size: 13px;
  color: var(--ink-500);
}

.contact .btn-grad {
  height: 42px;
  padding: 0 20px;
  border-radius: 11px;
  font-size: 13.5px;
}
</style>
